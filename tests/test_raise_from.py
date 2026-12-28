"""Tests for raise X from Y (exception chaining)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── raise X from Y ────────────────────────────────────────────────────────────

def test_raise_from_basic():
    """raise X from Y: exception is caught; cause is stored on __cause__."""
    env = run("""
caught = false
cause_val = null
try:
    try:
        raise ValueError('root cause')
    except ValueError as e:
        raise RuntimeError('wrapper') from e
except RuntimeError as err:
    caught = true
""")
    assert env["caught"] is True


def test_raise_from_caught_as_runtime():
    """The raised exception (X) is the one that propagates."""
    env = run("""
caught_type = 'none'
try:
    raise RuntimeError('outer') from ValueError('inner')
except RuntimeError:
    caught_type = 'runtime'
except ValueError:
    caught_type = 'value'
""")
    assert env["caught_type"] == "runtime"


def test_raise_from_none():
    """raise X from null suppresses chaining (sets __suppress_context__)."""
    env = run("""
caught = false
try:
    raise ValueError('error') from null
except ValueError:
    caught = true
""")
    assert env["caught"] is True


def test_raise_from_in_except():
    """raise X from Y while handling another exception."""
    env = run("""
outer_caught = false
try:
    try:
        x = 1 / 0
    except ZeroDivisionError:
        raise ValueError('converted') from null
except ValueError:
    outer_caught = true
""")
    assert env["outer_caught"] is True


def test_raise_from_reraise():
    """Basic raise X from Y where Y is a new exception instance."""
    env = run("""
caught = false
try:
    raise RuntimeError('msg') from TypeError('cause')
except RuntimeError:
    caught = true
""")
    assert env["caught"] is True


# ── raise X from Y with real Python exception classes ─────────────────────────
# TypeError/KeyError/NotImplementedError etc. are re-exported from Python as
# real classes (unlike EL's ExceptionClass-backed ValueError/RuntimeError).
# Previously a `from` cause sent a real Python exception instance through the
# generic BaseException(value) wrap, changing its __type__ to BaseException so
# `except TypeError:`/`except KeyError:` no longer matched it.

def test_raise_real_python_type_from_cause_preserves_type():
    env = run("""
caught = 'none'
try:
    raise TypeError('outer') from ValueError('inner')
except ValueError:
    caught = 'value'
except TypeError:
    caught = 'type'
except BaseException:
    caught = 'base'
""")
    assert env["caught"] == "type"


def test_raise_real_python_exception_from_bound_cause():
    env = run("""
caught = 'none'
try:
    try:
        raise ValueError('root')
    except ValueError as e:
        raise TypeError('wrap') from e
except ValueError:
    caught = 'value'
except TypeError:
    caught = 'type'
except BaseException:
    caught = 'base'
""")
    assert env["caught"] == "type"


def test_raise_keyerror_from_el_exception_cause():
    env = run("""
caught = false
try:
    try:
        raise ValueError('root')
    except ValueError:
        raise KeyError('k') from ValueError('cause')
except KeyError:
    caught = true
""")
    assert env["caught"] is True


def test_raise_real_python_exception_from_null_preserves_type():
    env = run("""
caught = false
try:
    raise TypeError('outer') from null
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_raise_bare_real_python_class_from_cause_preserves_type():
    env = run("""
caught = false
try:
    raise NotImplementedError from ValueError('cause')
except NotImplementedError:
    caught = true
""")
    assert env["caught"] is True


def test_raise_real_python_exception_sets_python_cause():
    code = "raise TypeError('outer') from ValueError('inner')"
    interp = Interpreter()
    with pytest.raises(TypeError) as excinfo:
        interp.exec(Parser(Lexer(code).lex()).parse())
    assert isinstance(excinfo.value.__cause__, ValueError)


def test_optimizer_preserves_raise_from_cause():
    from el.optimizer import optimize_block
    from el.ast_nodes import RaiseStmt

    program = optimize_block(Parser(Lexer(
        "raise TypeError('outer') from ValueError('inner')"
    ).lex()).parse())

    found = []
    def walk(node):
        if isinstance(node, RaiseStmt):
            found.append(node)
        for attr in ('statements',):
            for sub in getattr(node, attr, []) or []:
                walk(sub)
        for attr in ('body', 'try_block', 'finally_block', 'else_block'):
            sub = getattr(node, attr, None)
            if sub is not None:
                walk(sub)
        for handler in getattr(node, 'handlers', []) or []:
            if len(handler) >= 3 and handler[2] is not None:
                walk(handler[2])

    walk(program)
    assert len(found) == 1
    assert found[0].cause is not None
