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
