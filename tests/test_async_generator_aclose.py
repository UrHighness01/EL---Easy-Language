"""Regression test: an async generator object had no aclose()/asend()/
athrow() methods at all, so `await some_async_gen.aclose()` crashed
with an unrelated "Left side of '.' must be a module, class, or
instance" attribute error instead of actually closing the generator,
matching real Python's AsyncGenerator protocol.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_async_generator_aclose_does_not_crash():
    interp = run_code("""
import asyncio

async def agen():
    yield 1
    yield 2

async def consume():
    g = agen()
    v = await g.__anext__()
    await g.aclose()
    return v

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == 1


def test_async_generator_asend_works():
    interp = run_code("""
import asyncio

async def agen():
    yield 1

async def consume():
    g = agen()
    return await g.asend(null)

result = asyncio.run(consume())
""")
    assert interp.env.values["result"] == 1
