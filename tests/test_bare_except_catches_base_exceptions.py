"""Regression test: a bare `except:`/`except e:` (and any unrecognized
type name) must catch a raw BaseException (KeyboardInterrupt, SystemExit,
GeneratorExit, asyncio.CancelledError), not just Exception subclasses,
matching real Python where only a *typed* `except Exception:` excludes
them.

EL binds KeyboardInterrupt/SystemExit directly to the real Python types
(see install_builtins), so `raise KeyboardInterrupt()` raises the actual
Python exception via RaiseStmt's `isinstance(value, BaseException): raise
value`. Both TryExcept's sync and async Python-exception branches only
caught `Exception` (plus `asyncio.CancelledError` as a special case in the
async path), so that raw BaseException skipped every handler - including
a bare `except:` - and escaped the try/except entirely, propagating out
of the interpreter itself.
"""
from __future__ import annotations

import pytest

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_bare_except_catches_keyboard_interrupt():
    env = run("""
try:
    raise KeyboardInterrupt()
except:
    r = "caught"
""")
    assert env["r"] == "caught"


def test_bare_except_catches_system_exit():
    env = run("""
try:
    raise SystemExit(1)
except:
    r = "caught"
""")
    assert env["r"] == "caught"


def test_typed_except_exception_does_not_catch_keyboard_interrupt():
    env = run("""
try:
    try:
        raise KeyboardInterrupt()
    except Exception:
        r = "wrong"
except KeyboardInterrupt:
    r = "propagated"
""")
    assert env["r"] == "propagated"


def test_typed_except_base_exception_catches_it():
    env = run("""
try:
    raise KeyboardInterrupt()
except BaseException:
    r = "caught"
""")
    assert env["r"] == "caught"


def test_bare_except_with_var_binds_it():
    env = run("""
try:
    raise KeyboardInterrupt("x")
except Exception as e:
    r = "wrong"
except BaseException as e:
    r = str(e)
""")
    assert env["r"] == "x"


def test_ordinary_exception_handling_still_works():
    env = run("""
try:
    raise ValueError("x")
except ValueError as e:
    r = str(e)
""")
    assert env["r"] == "x"


def test_async_bare_except_catches_keyboard_interrupt():
    env = run("""
import asyncio
async def main():
    try:
        raise KeyboardInterrupt()
    except:
        return "caught"
r = asyncio.run(main())
""")
    assert env["r"] == "caught"
