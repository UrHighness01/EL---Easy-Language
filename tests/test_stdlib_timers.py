"""Tests for the timers stdlib module (set_timeout/set_interval)."""
from __future__ import annotations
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


def test_set_timeout_calls_el_function():
    # Regression test: set_timeout/set_interval handed the EL callback
    # straight to a plain Python call (callback(*args, **kwargs)), which
    # crashes on EL's (interp, args) calling convention - the callback
    # never actually ran.
    env = run("""
import timers
import asyncio

fired = [false]

async def main():
    def cb():
        fired[0] = true
    timers.set_timeout(cb, 0.01)
    await asyncio.sleep(0.05)

asyncio.run(main())
""")
    assert env["fired"][0] is True


def test_set_timeout_passes_args_and_kwargs():
    env = run("""
import timers
import asyncio

total = [0]

async def main():
    def cb(x, y=2):
        total[0] = x + y
    timers.set_timeout(cb, 0.01, 3, y=10)
    await asyncio.sleep(0.05)

asyncio.run(main())
""")
    assert env["total"][0] == 13


def test_set_interval_calls_el_function_repeatedly():
    env = run("""
import timers
import asyncio

count = [0]

async def main():
    def cb():
        count[0] += 1
    task = timers.set_interval(cb, 0.01)
    await asyncio.sleep(0.05)
    timers.clear_timer(task)

asyncio.run(main())
""")
    assert env["count"][0] > 1


def test_set_timeout_forwards_kwargs_to_builtin_callback():
    # Regression test: _call_callback only stashed kwargs on
    # _pending_kw_values (which BuiltinFunction ignores - it reads
    # _pending_kw_capture) and then called callback(interp, args) without
    # kwargs, so a builtin callback like print silently dropped sep/end/etc.
    env = run("""
import timers
import asyncio
import contextlib
import io

buf = io.StringIO()
async def main():
    with contextlib.redirect_stdout(buf):
        timers.set_timeout(print, 0.01, "hi", "there", sep="-", end="!")
        await asyncio.sleep(0.05)
asyncio.run(main())
out = buf.getvalue()
""")
    assert env["out"] == "hi-there!"
