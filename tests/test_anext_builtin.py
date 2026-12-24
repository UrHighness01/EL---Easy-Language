"""Tests for the anext() builtin.

Regression coverage: anext() didn't exist at all, so
`await anext(async_gen)` always raised "Undefined variable 'anext'".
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


def test_anext_basic():
    code = """
async def agen():
    for i in range(3):
        yield i

async def main():
    g = agen()
    a = await anext(g)
    b = await anext(g)
    return [a, b]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [0, 1]


def test_anext_with_default():
    code = """
async def agen():
    yield 1

async def main():
    g = agen()
    a = await anext(g)
    b = await anext(g, "default")
    return [a, b]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [1, "default"]


def test_anext_raises_stop_async_iteration_without_default():
    code = """
async def agen():
    yield 1

async def main():
    g = agen()
    await anext(g)
    try:
        await anext(g)
        return "no error"
    except StopAsyncIteration:
        return "caught"

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == "caught"


def test_anext_on_el_class_async_iterator():
    code = """
class Counter:
    def __init__(limit):
        self.i = 0
        self.limit = limit
    def __aiter__():
        return self
    async def __anext__():
        if self.i >= self.limit:
            raise StopAsyncIteration
        self.i += 1
        return self.i

async def main():
    c = Counter(2)
    a = await anext(c)
    b = await anext(c)
    return [a, b]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [1, 2]


def test_aiter_builtin():
    # Regression test: aiter() didn't exist at all.
    code = """
async def agen():
    yield 1
    yield 2

async def main():
    it = aiter(agen())
    a = await anext(it)
    b = await anext(it)
    return [a, b]

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == [1, 2]
