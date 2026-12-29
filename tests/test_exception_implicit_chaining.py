"""Implicit exception chaining (PEP 3134) in EL.

Before this fix, `raise ValueError(...)` inside an `except` handler never
recorded the handled exception as __context__ on the new exception, and
`raise X from Y` did not set __suppress_context__ = True (only `from null`
did). Also `raise e` on a caught exception variable lost its type because
the _ExceptionValue wrapper fell through to the generic BaseException wrap.

Semantics verified against CPython 3.x.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_explicit_raise_in_except_sets_context():
    env = run("""
try:
    try:
        raise KeyError("k")
    except KeyError:
        raise ValueError("v")
except ValueError as e:
    r = [type(e.__context__).__name__, e.__cause__, e.__suppress_context__]
""")
    assert env["r"] == ["KeyError", None, False]


def test_raise_from_sets_context_and_suppress():
    env = run("""
try:
    try:
        raise KeyError("k")
    except KeyError:
        raise ValueError("v") from TypeError("t")
except ValueError as e:
    r = [type(e.__context__).__name__, type(e.__cause__).__name__, e.__suppress_context__]
""")
    assert env["r"] == ["KeyError", "TypeError", True]


def test_raise_from_null_sets_context_and_suppress():
    env = run("""
try:
    try:
        raise KeyError("k")
    except KeyError:
        raise ValueError("v") from null
except ValueError as e:
    r = [type(e.__context__).__name__, e.__cause__, e.__suppress_context__]
""")
    assert env["r"] == ["KeyError", None, True]


def test_raise_from_outside_handler_has_no_context():
    env = run("""
try:
    raise ValueError("v") from TypeError("t")
except ValueError as e:
    r = [e.__context__, e.__suppress_context__]
""")
    assert env["r"] == [None, True]


def test_reraise_caught_variable_preserves_type():
    env = run("""
out = "none"
try:
    try:
        raise ValueError("x")
    except ValueError as e:
        raise e
except ValueError:
    out = "value"
except BaseException:
    out = "base"
r = [out]
""")
    assert env["r"] == ["value"]


def test_reraise_same_object_keeps_null_context():
    env = run("""
try:
    try:
        raise KeyError("k")
    except KeyError as e:
        raise e
except KeyError as e2:
    r = [e2.__context__]
""")
    assert env["r"] == [None]


def test_implicit_builtin_error_escaping_handler_has_context():
    env = run("""
try:
    try:
        1 / 0
    except ZeroDivisionError:
        int("bad")
except ValueError as e:
    r = [type(e.__context__).__name__]
""")
    assert env["r"] == ["ZeroDivisionError"]


def test_implicit_builtin_error_caught_by_nested_handler_has_context():
    env = run("""
try:
    raise KeyError("k")
except KeyError:
    try:
        int("bad")
    except ValueError as e:
        r = [type(e.__context__).__name__]
""")
    assert env["r"] == ["KeyError"]


def test_exception_in_finally_has_context():
    env = run("""
try:
    try:
        raise KeyError("k")
    finally:
        int("bad")
except ValueError as e:
    r = [type(e.__context__).__name__]
""")
    assert env["r"] == ["KeyError"]


def test_raise_in_finally_has_context():
    env = run("""
try:
    try:
        raise KeyError("k")
    finally:
        raise ValueError("v")
except ValueError as e:
    r = [type(e.__context__).__name__]
""")
    assert env["r"] == ["KeyError"]


def test_no_active_exception_means_null_context():
    env = run("""
try:
    raise ValueError("v")
except ValueError as e:
    r = [e.__context__]
""")
    assert env["r"] == [None]


def test_async_implicit_chaining_context():
    env = run("""
r = null
async def f():
    try:
        try:
            1 / 0
        except ZeroDivisionError:
            int("bad")
    except ValueError as e:
        return type(e.__context__).__name__

async def main():
    global r
    r = await f()

import asyncio
asyncio.run(main())
""")
    assert env["r"] == "ZeroDivisionError"
