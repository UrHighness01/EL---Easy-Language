"""Tests for async comprehensions (list, dict, set)."""

import pytest
from el.interpreter import Interpreter
from el.parser import Parser
from el.lexer import Lexer


def run_async_test(code: str):
    """Helper to run async EL code."""
    interp = Interpreter()
    tokens = Lexer(code).lex()
    stmts = Parser(tokens).parse()
    interp.exec(stmts)
    return interp.env.get('result') if 'result' in interp.env.values else None

    # Execute and get result from async context
    async def _run():
        for stmt in stmts:
            await interp.exec_stmt_async(stmt)
        return interp.env.get('result') if 'result' in interp.env.values else None

    return asyncio.run(_run())


class TestAsyncListComprehensions:
    """Test async list comprehensions."""

    def test_basic_async_list_comp(self):
        """Test basic async list comprehension."""
        code = '''
async def gen():
    i = 0
    while i < 3:
        yield i * 2
        i = i + 1

result = await [x async for x in gen()]
'''
        result = run_async_test(code)
        assert result == [0, 2, 4]

    def test_async_list_comp_with_await(self):
        """Test async list comprehension with await in expression."""
        code = '''
async def double(x):
    return x * 2

async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = await [await double(x) async for x in gen()]
'''
        result = run_async_test(code)
        assert result == [0, 2, 4]

    def test_async_list_comp_with_condition(self):
        """Test async list comprehension with if condition."""
        code = '''
async def gen():
    i = 0
    while i < 6:
        yield i
        i = i + 1

result = await [x async for x in gen() if x % 2 == 0]
'''
        result = run_async_test(code)
        assert result == [0, 2, 4]

    def test_nested_async_list_comp(self):
        """Test nested async list comprehension."""
        code = '''
async def gen1():
    i = 0
    while i < 2:
        yield i
        i = i + 1

async def gen2(x):
    j = 0
    while j < 2:
        yield x * 10 + j
        j = j + 1

result = await [y async for x in gen1() async for y in gen2(x)]
'''
        result = run_async_test(code)
        assert result == [0, 1, 10, 11]

    def test_mixed_async_sync_list_comp(self):
        """Test list comprehension with both async and sync loops."""
        code = '''
async def gen():
    i = 0
    while i < 2:
        yield i
        i = i + 1

result = await [x * 10 + y async for x in gen() for y in [0, 1]]
'''
        result = run_async_test(code)
        assert result == [0, 1, 10, 11]

    def test_async_list_comp_error_in_sync(self):
        """Test that async list comp raises error in sync context."""
        code = '''
async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = [x async for x in gen()]  # Should error - not in async context
'''
        with pytest.raises(Exception) as exc_info:
            run_async_test(code)
        assert "async context" in str(exc_info.value).lower()


class TestAsyncDictComprehensions:
    """Test async dict comprehensions."""

    def test_basic_async_dict_comp(self):
        """Test basic async dict comprehension."""
        code = '''
async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = await {x: x * 2 async for x in gen()}
'''
        result = run_async_test(code)
        assert result == {0: 0, 1: 2, 2: 4}

    def test_async_dict_comp_with_await(self):
        """Test async dict comprehension with await in key/value."""
        code = '''
async def get_key(x):
    return "key_" + str(x)

async def get_value(x):
    return x * 10

async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = await {await get_key(x): await get_value(x) async for x in gen()}
'''
        result = run_async_test(code)
        assert result == {'key_0': 0, 'key_1': 10, 'key_2': 20}

    def test_async_dict_comp_with_condition(self):
        """Test async dict comprehension with if condition."""
        code = '''
async def gen():
    i = 0
    while i < 6:
        yield i
        i = i + 1

result = await {x: x * 2 async for x in gen() if x % 2 == 0}
'''
        result = run_async_test(code)
        assert result == {0: 0, 2: 4, 4: 8}

    def test_nested_async_dict_comp(self):
        """Test nested async dict comprehension."""
        code = '''
async def gen1():
    i = 0
    while i < 2:
        yield i
        i = i + 1

async def gen2(x):
    j = 0
    while j < 2:
        yield j
        j = j + 1

result = await {str(x) + "_" + str(y): x * 10 + y async for x in gen1() async for y in gen2(x)}
'''
        result = run_async_test(code)
        assert result == {'0_0': 0, '0_1': 1, '1_0': 10, '1_1': 11}


class TestAsyncSetComprehensions:
    """Test async set comprehensions."""

    def test_basic_async_set_comp(self):
        """Test basic async set comprehension."""
        code = '''
async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = await {x * 2 async for x in gen()}
'''
        result = run_async_test(code)
        assert result == {0, 2, 4}

    def test_async_set_comp_with_await(self):
        """Test async set comprehension with await in expression."""
        code = '''
async def triple(x):
    return x * 3

async def gen():
    i = 0
    while i < 3:
        yield i
        i = i + 1

result = await {await triple(x) async for x in gen()}
'''
        result = run_async_test(code)
        assert result == {0, 3, 6}

    def test_async_set_comp_with_condition(self):
        """Test async set comprehension with if condition."""
        code = '''
async def gen():
    i = 0
    while i < 6:
        yield i
        i = i + 1

result = await {x async for x in gen() if x % 2 == 1}
'''
        result = run_async_test(code)
        assert result == {1, 3, 5}

    def test_async_set_comp_deduplication(self):
        """Test that async set comprehension deduplicates values."""
        code = '''
async def gen():
    i = 0
    while i < 6:
        yield i
        i = i + 1

result = await {x % 3 async for x in gen()}
'''
        result = run_async_test(code)
        assert result == {0, 1, 2}


class TestAsyncComprehensionEdgeCases:
    """Test edge cases and error handling."""

    def test_async_comp_with_python_async_gen(self):
        """Test async comprehension with Python async generator."""
        code = '''
import asyncio

async def python_gen():
    i = 0
    while i < 3:
        await asyncio.sleep(0)
        yield i * 2
        i = i + 1

result = await [x async for x in python_gen()]
'''
        result = run_async_test(code)
        assert result == [0, 2, 4]

    def test_async_comp_with_sync_iterator(self):
        """Test async comprehension with sync iterator (should work)."""
        code = '''
result = await [x * 2 async for x in [1, 2, 3]]
'''
        result = run_async_test(code)
        assert result == [2, 4, 6]

    def test_triple_nested_async_comp(self):
        """Test triple nested async comprehension."""
        code = '''
async def gen():
    i = 0
    while i < 2:
        yield i
        i = i + 1

result = await [x * 100 + y * 10 + z async for x in gen() async for y in gen() async for z in gen()]
'''
        result = run_async_test(code)
        expected = [
            0, 1,      # x=0, y=0, z=0,1
            10, 11,    # x=0, y=1, z=0,1
            100, 101,  # x=1, y=0, z=0,1
            110, 111   # x=1, y=1, z=0,1
        ]
        assert result == expected

    def test_async_comp_with_complex_condition(self):
        """Test async comprehension with complex condition."""
        code = '''
async def is_even(x):
    return x % 2 == 0

async def gen():
    i = 0
    while i < 10:
        yield i
        i = i + 1

result = await [x async for x in gen() if await is_even(x) and x > 2]
'''
        result = run_async_test(code)
        assert result == [4, 6, 8]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])


def test_async_list_comp_tuple_unpacking():
    code = '''
async def gen():
    yield (1, 2)
    yield (3, 4)

result = await [a + b async for a, b in gen()]
'''
    result = run_async_test(code)
    assert result == [3, 7]
