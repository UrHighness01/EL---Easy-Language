"""Regression tests: a bare `raise` inside an except handler must
re-raise the handler's active exception even after a nested try/except
statement runs (sync and async), instead of the nested statement's
finally clearing the interpreter-wide current_exception."""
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


def test_bare_raise_after_nested_try_except_in_handler():
    interp = run_code("""
result = 'none'
try:
    try:
        raise ValueError('orig')
    except ValueError:
        try:
            raise KeyError('inner')
        except KeyError:
            pass
        raise
except ValueError as e:
    result = 'value:' + str(e)
except Exception as e:
    result = 'other:' + str(e)
""")
    assert interp.env.get("result") == "value:orig"


def test_bare_raise_after_inner_try_without_exception_in_handler():
    interp = run_code("""
result = 'none'
try:
    try:
        raise ValueError('orig')
    except ValueError:
        try:
            x = 1
        except KeyError:
            pass
        raise
except ValueError as e:
    result = 'value:' + str(e)
except Exception as e:
    result = 'other:' + str(e)
""")
    assert interp.env.get("result") == "value:orig"


def test_bare_raise_after_helper_function_try_in_handler():
    interp = run_code("""
def helper():
    try:
        y = 1
    except KeyError:
        pass

result = 'none'
try:
    try:
        raise ValueError('orig')
    except ValueError:
        helper()
        raise
except ValueError as e:
    result = 'value:' + str(e)
except Exception as e:
    result = 'other:' + str(e)
""")
    assert interp.env.get("result") == "value:orig"


def test_bare_raise_after_nested_python_exception_handler():
    # Outer active exception is EL-era ValueError; inner try/except catches
    # a raw Python KeyError raised by a dict subscript and handles it.
    interp = run_code("""
result = 'none'
try:
    try:
        raise ValueError('orig')
    except ValueError:
        d = {'a': 1}
        try:
            d['missing']
        except KeyError:
            pass
        raise
except ValueError as e:
    result = 'value:' + str(e)
except Exception as e:
    result = 'other:' + str(e)
""")
    assert interp.env.get("result") == "value:orig"


def test_bare_raise_async_after_nested_try_except_in_handler():
    interp = run_code("""
async def main():
    try:
        try:
            raise ValueError('orig-async')
        except ValueError:
            try:
                raise KeyError('inner')
            except KeyError:
                pass
            raise
    except ValueError as e:
        return 'value:' + str(e)
    except Exception as e:
        return 'other:' + str(e)
    return 'none'

result = await main()
""")
    assert interp.env.get("result") == "value:orig-async"


def test_bare_raise_async_after_nested_matching_handler():
    interp = run_code("""
async def main():
    try:
        try:
            raise ValueError('orig-async')
        except ValueError:
            try:
                raise KeyError('inner')
            except KeyError:
                pass
            return 'survived'
    except ValueError as e:
        return 'value:' + str(e)
    except Exception as e:
        return 'other:' + str(e)
    return 'none'

result = await main()
""")
    assert interp.env.get("result") == "survived"
