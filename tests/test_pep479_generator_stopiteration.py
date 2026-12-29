"""PEP 479: StopIteration escaping a generator becomes RuntimeError.

Raising StopIteration inside a generator (or having an exhausted next()
called inside it) must surface as RuntimeError('generator raised
StopIteration') with the original StopIteration as __cause__, instead of
looking like normal generator exhaustion. Async generators must raise
RuntimeError('async generator raised StopIteration' /
'async generator raised StopAsyncIteration').

Previously EL let the StopIteration / StopAsyncIteration escape directly.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_sync_generator_stopiteration_becomes_runtime_error():
    env = run("""
def g():
    yield 1
    raise StopIteration()
gg = g()
next(gg)
r = "none"
try:
    next(gg)
except RuntimeError as e:
    r = str(e)
except StopIteration:
    r = "StopIteration"
""")
    assert env["r"] == "generator raised StopIteration"


def test_sync_generator_stopiteration_cause_chained():
    env = run("""
def g():
    yield 1
    raise StopIteration("payload")
gg = g()
next(gg)
try:
    next(gg)
except RuntimeError as e:
    r = [type(e.__cause__).__name__, e.__cause__.value]
""")
    assert env["r"] == ["StopIteration", "payload"]


def test_sync_generator_exhausted_next_inside_becomes_runtime_error():
    env = run("""
def g():
    yield 1
    next(iter([]))
gg = g()
next(gg)
try:
    next(gg)
except RuntimeError as e:
    r = str(e)
""")
    assert env["r"] == "generator raised StopIteration"


def test_sync_generator_stopiteration_caught_inside_is_fine():
    env = run("""
def g():
    yield 1
    try:
        raise StopIteration()
    except StopIteration:
        yield 2
gg = g()
r = [next(gg), next(gg)]
""")
    assert env["r"] == [1, 2]


def test_sync_generator_return_value_still_stopiteration():
    env = run("""
def g():
    yield 1
    return 5
gg = g()
next(gg)
try:
    next(gg)
except StopIteration as e:
    r = e.value
""")
    assert env["r"] == 5


def test_yield_from_return_value_still_works():
    env = run("""
def inner():
    yield 1
    return 7
def outer():
    v = yield from inner()
    yield v
r = list(outer())
""")
    assert env["r"] == [1, 7]


def test_async_generator_stopiteration_becomes_runtime_error():
    env = run("""
import asyncio
async def ag():
    yield 1
    raise StopIteration()
async def main():
    try:
        async for x in ag():
            pass
    except RuntimeError as e:
        return str(e)
    except StopIteration:
        return "StopIteration"
r = asyncio.run(main())
""")
    assert env["r"] == "async generator raised StopIteration"


def test_async_generator_stopasynciteration_becomes_runtime_error():
    env = run("""
import asyncio
async def ag():
    yield 1
    raise StopAsyncIteration()
async def main():
    try:
        async for x in ag():
            pass
    except RuntimeError as e:
        return str(e)
    except StopAsyncIteration:
        return "StopAsyncIteration"
r = asyncio.run(main())
""")
    assert env["r"] == "async generator raised StopAsyncIteration"


def test_async_generator_normal_still_works():
    env = run("""
import asyncio
async def ag():
    yield 1
    yield 2
async def main():
    out = []
    async for x in ag():
        out.append(x)
    return out
r = asyncio.run(main())
""")
    assert env["r"] == [1, 2]
