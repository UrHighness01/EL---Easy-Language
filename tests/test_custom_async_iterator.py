"""Regression test: a user-defined EL class implementing the async
iterator protocol (__aiter__ returning self, __anext__ raising
StopAsyncIteration) must work with `async for`/async comprehensions.

Previously, every `async for`/async-comprehension code path checked
`hasattr(obj, '__aiter__')` using native Python attribute lookup, which
never sees an EL class's own __aiter__ method (an ELInstance carries no
real Python __aiter__ attribute) - so any custom async iterator failed
immediately with "Object does not support async iteration". It only
worked for Python-native async generators/iterators coming through FFI.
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


def test_async_for_over_custom_el_async_iterator():
    code = """
import asyncio

class AsyncRange:
    def __init__(n):
        self.n = n
        self.i = 0
    def __aiter__():
        return self
    async def __anext__():
        if self.i >= self.n:
            raise StopAsyncIteration()
        v = self.i
        self.i = self.i + 1
        return v

async def main():
    results = []
    async for x in AsyncRange(5):
        results.append(x)
    return results

result = asyncio.run(main())
"""
    interp = run_code(code)
    assert interp.env.get("result") == [0, 1, 2, 3, 4]


def test_async_comprehension_over_custom_el_async_iterator():
    code = """
import asyncio

class AsyncRange:
    def __init__(n):
        self.n = n
        self.i = 0
    def __aiter__():
        return self
    async def __anext__():
        if self.i >= self.n:
            raise StopAsyncIteration()
        v = self.i
        self.i = self.i + 1
        return v

async def main():
    return [x * 10 async for x in AsyncRange(3)]

result = asyncio.run(main())
"""
    interp = run_code(code)
    assert interp.env.get("result") == [0, 10, 20]


def test_stop_async_iteration_is_a_builtin_name():
    code = """
caught = false
try:
    raise StopAsyncIteration()
except StopAsyncIteration:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get("caught") is True
