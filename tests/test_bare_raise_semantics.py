"""Regression tests for bare `raise` active-exception semantics.

Covers:
- Bare `raise` with no active exception is a catchable RuntimeError, not
  an uncatchable UserExceptionEL(None) ("Error: None").
- Bare `raise` inside an `except*` handler re-raises the matched subgroup
  instead of UserExceptionEL(None), and works in async functions too.
- A nested EL exception handler inside an outer raw-Python-exception
  handler must not let the stale outer raw exception shadow the inner
  handler's active exception.
- A `finally` block sees the exception currently propagating through it
  (unhandled raw exception, or one raised from a handler), and sees no
  active exception once a caught exception was handled.
- The enclosing handler's active exception is restored after an inner
  try/finally lets an exception propagate out and be caught outside it.
"""
from __future__ import annotations
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_bare_raise_outside_handler_is_runtime_error():
    interp = run_code("""
result = 'none'
msg_nonempty = false
try:
    raise
except ValueError:
    result = 'value'
except RuntimeError as e:
    result = 'runtime'
    msg_nonempty = len(str(e)) > 0
except Exception:
    result = 'other'
""")
    assert interp.env.get("result") == "runtime"
    assert interp.env.get("msg_nonempty") is True


def test_bare_raise_outside_handler_catchable_by_bare_except():
    interp = run_code("""
result = 'none'
try:
    raise
except:
    result = 'caught'
""")
    assert interp.env.get("result") == "caught"


def test_bare_raise_outside_handler_async():
    interp = run_code("""
async def main():
    try:
        raise
    except RuntimeError:
        return 'runtime'
    except Exception:
        return 'other'
    return 'none'

result = await main()
""")
    assert interp.env.get("result") == "runtime"


def test_bare_raise_in_except_star_reraises_matched_subgroup():
    interp = run_code("""
result = 'none'
try:
    try:
        raise ExceptionGroup('g', [ValueError('v')])
    except* ValueError:
        try:
            raise
        except Exception as e:
            result = 'caught:' + str(len(e.exceptions))
except Exception as e:
    result = 'outer:' + str(e)
""")
    assert interp.env.get("result") == "caught:1"


def test_bare_raise_in_except_star_propagates_matched_subgroup():
    interp = run_code("""
result = 'none'
try:
    try:
        raise ExceptionGroup('g', [ValueError('v')])
    except* ValueError:
        raise
except Exception as e:
    result = 'outer:' + str(len(e.exceptions))
""")
    assert interp.env.get("result") == "outer:1"


def test_bare_raise_in_except_star_async():
    interp = run_code("""
async def main():
    try:
        try:
            raise ExceptionGroup('g', [ValueError('v')])
        except* ValueError:
            try:
                raise
            except Exception as e:
                return 'caught:' + str(len(e.exceptions))
    except Exception as e:
        return 'outer:' + str(len(e.exceptions))
    return 'none'

result = await main()
""")
    assert interp.env.get("result") == "caught:1"


def test_inner_el_handler_bare_raise_shadows_outer_raw_handler():
    interp = run_code("""
result = 'none'
try:
    d = {'a': 1}
    d['missing']
except KeyError:
    try:
        try:
            raise ValueError('inner-el')
        except ValueError:
            raise
    except ValueError as e:
        result = 'value:' + str(e)
    except KeyError as e:
        result = 'key:' + str(e)
""")
    assert interp.env.get("result") == "value:inner-el"


def test_inner_el_handler_bare_raise_shadows_outer_raw_handler_async():
    interp = run_code("""
async def main():
    try:
        d = {'a': 1}
        d['missing']
    except KeyError:
        try:
            try:
                raise ValueError('inner-el')
            except ValueError:
                raise
        except ValueError as e:
            return 'value:' + str(e)
        except KeyError as e:
            return 'key:' + str(e)
    return 'none'

result = await main()
""")
    assert interp.env.get("result") == "value:inner-el"


def test_bare_raise_in_finally_reraises_unhandled_raw_exception():
    interp = run_code("""
result = 'none'
try:
    try:
        d = {}
        d['missing']
    finally:
        raise
except KeyError:
    result = 'key'
except RuntimeError:
    result = 'runtime'
except Exception:
    result = 'other'
""")
    assert interp.env.get("result") == "key"


def test_bare_raise_in_finally_after_handled_el_exception_is_runtime_error():
    interp = run_code("""
result = 'none'
try:
    try:
        raise ValueError('x')
    except ValueError:
        pass
    finally:
        raise
except ValueError:
    result = 'value'
except RuntimeError:
    result = 'runtime'
except Exception:
    result = 'other'
""")
    assert interp.env.get("result") == "runtime"


def test_bare_raise_in_finally_after_handled_raw_exception_is_runtime_error():
    interp = run_code("""
result = 'none'
try:
    try:
        d = {}
        d['missing']
    except KeyError:
        pass
    finally:
        raise
except KeyError:
    result = 'key'
except RuntimeError:
    result = 'runtime'
except Exception:
    result = 'other'
""")
    assert interp.env.get("result") == "runtime"


def test_finally_sees_exception_raised_from_handler():
    interp = run_code("""
order = []
try:
    try:
        raise ValueError('v')
    except ValueError:
        raise KeyError('k')
    finally:
        try:
            raise
        except KeyError:
            order.append('finally-key')
except KeyError:
    order.append('outer-key')
""")
    assert interp.env.get("order") == ["finally-key", "outer-key"]


def test_outer_handler_active_preserved_after_inner_propagated_raw():
    interp = run_code("""
result = 'none'
try:
    raise ValueError('outer')
except ValueError:
    try:
        try:
            d = {}
            d['missing']
        finally:
            pass
    except KeyError:
        pass
    try:
        raise
    except ValueError as e:
        result = 'value:' + str(e)
""")
    assert interp.env.get("result") == "value:outer"
