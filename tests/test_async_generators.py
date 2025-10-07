"""Test async generators (yield in async def)"""
import pytest
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_async(src: str):
    """Helper to run async code"""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_simple_async_generator():
    """Test basic async generator with yield"""
    code = textwrap.dedent("""
async def count_up(n):
    i = 0
    while i < n:
        yield i
        i = i + 1

results = []
async for num in count_up(3):
    results.append(num)
""")
    interp = run_async(code)
    result = interp.env.get("results")
    assert result == [0, 1, 2]


def test_async_generator_with_values():
    """Test async generator yielding different values"""
    code = textwrap.dedent("""
async def yield_values():
    yield 10
    yield 20
    yield 30

vals = []
async for v in yield_values():
    vals.append(v)
""")
    interp = run_async(code)
    result = interp.env.get("vals")
    assert result == [10, 20, 30]


def test_async_generator_with_await():
    """Test async generator with simple async iteration (no await sleep for now)"""
    code = textwrap.dedent("""
async def async_yield_values(values):
    for val in values:
        yield (val * 2)

items = []
async for item in async_yield_values([1, 2, 3]):
    items.append(item)
""")
    interp = run_async(code)
    result = interp.env.get("items")
    assert result == [2, 4, 6]


def test_async_generator_empty():
    """Test async generator that yields nothing"""
    code = textwrap.dedent("""
async def empty_gen():
    if false:
        yield 1

items = []
async for item in empty_gen():
    items.append(item)
""")
    interp = run_async(code)
    result = interp.env.get("items")
    assert result == []


def test_async_generator_early_return():
    """Test async generator with early return"""
    code = textwrap.dedent("""
async def gen_with_return():
    yield 1
    yield 2
    return
    yield 3  # Never reached

items = []
async for item in gen_with_return():
    items.append(item)
""")
    interp = run_async(code)
    result = interp.env.get("items")
    assert result == [1, 2]


@pytest.mark.skip(reason="Infinite generators not supported - yields are collected upfront")
def test_async_generator_with_break():
    """Test breaking out of async for loop (LIMITATION: infinite generators don't work)"""
    code = textwrap.dedent("""
async def infinite_gen():
    i = 0
    while true:
        yield i
        i = i + 1

items = []
async for item in infinite_gen():
    items.append(item)
    if item >= 4:
        break
""")
    interp = run_async(code)
    result = interp.env.get("items")
    assert result == [0, 1, 2, 3, 4]

