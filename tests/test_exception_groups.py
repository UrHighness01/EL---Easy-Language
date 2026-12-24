"""Tests for ExceptionGroup and except* syntax."""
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


# ── ExceptionGroup construction ───────────────────────────────────────────────

def test_exception_group_create():
    """ExceptionGroup(msg, [e1, e2]) creates a group object."""
    env = run("""
eg = ExceptionGroup('multiple errors', [ValueError('a'), TypeError('b')])
msg = eg.message
count = len(eg.exceptions)
""")
    assert env["msg"] == "multiple errors"
    assert env["count"] == 2


def test_exception_group_raise():
    """Raising ExceptionGroup can be caught with bare except."""
    env = run("""
caught = false
try:
    raise ExceptionGroup('oops', [ValueError('x')])
except:
    caught = true
""")
    assert env["caught"] is True


# ── except* ───────────────────────────────────────────────────────────────────

def test_except_star_catches_type():
    """except* TypeError catches TypeError members; unmatched re-raised."""
    env = run("""
caught_te = false
caught_remaining = false
try:
    try:
        raise ExceptionGroup('group', [TypeError('bad type'), ValueError('bad val')])
    except* TypeError as eg:
        caught_te = true
        te_count = len(eg.exceptions)
except:
    caught_remaining = true
""")
    assert env["caught_te"] is True
    assert env["te_count"] == 1
    assert env["caught_remaining"] is True


def test_except_star_multiple_branches():
    """except* can have multiple branches for different types."""
    env = run("""
te_caught = false
ve_caught = false
try:
    raise ExceptionGroup('multi', [TypeError('t'), ValueError('v')])
except* TypeError as eg:
    te_caught = true
except* ValueError as eg:
    ve_caught = true
""")
    assert env["te_caught"] is True
    assert env["ve_caught"] is True


def test_except_star_unmatched_reraises():
    """Exceptions not matched by any except* are re-raised."""
    env = run("""
outer_caught = false
inner_caught = false
try:
    try:
        raise ExceptionGroup('mix', [TypeError('t'), KeyError('k')])
    except* TypeError:
        inner_caught = true
except:
    outer_caught = true
""")
    assert env["inner_caught"] is True
    assert env["outer_caught"] is True  # KeyError was re-raised


def test_except_star_no_match_reraises():
    """If no branch matches, the full group propagates."""
    env = run("""
caught = false
try:
    try:
        raise ExceptionGroup('group', [ValueError('v')])
    except* TypeError:
        pass
except:
    caught = true
""")
    assert env["caught"] is True


def test_exception_group_str_and_repr(capsys):
    """str()/print() on a caught ExceptionGroup previously showed the raw
    Python object repr (<el.interpreter.ELExceptionGroup object at 0x...>)
    instead of a readable message, since the class had no __str__/__repr__.
    """
    run("""
try:
    raise ExceptionGroup('boom', [ValueError('v')])
except* ValueError as eg:
    print(eg)
    print(str(eg))
""")
    out = capsys.readouterr().out.strip().splitlines()
    assert out == ["boom (1 sub-exception)", "boom (1 sub-exception)"]
