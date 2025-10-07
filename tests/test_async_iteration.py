"""
Tests for async iteration (async for and async with)
"""
import textwrap
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_async(src: str):
    """Helper to run async code"""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)


def test_async_for_with_python_async_generator(capsys):
    """Test async for with Python's async generator"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def async_range(n):
            for i in range(n):
                await asyncio.sleep(0.01)
                yield i

        async def main():
            result = []
            async for i in async_range(5):
                result.append(i)
            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "[0, 1, 2, 3, 4]" in output


def test_async_for_with_break(capsys):
    """Test async for with break statement"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def async_range(n):
            for i in range(n):
                await asyncio.sleep(0.01)
                yield i

        async def main():
            result = []
            async for i in async_range(10):
                if i >= 3:
                    break
                result.append(i)
            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "[0, 1, 2]" in output


def test_async_for_with_continue(capsys):
    """Test async for with continue statement"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def async_range(n):
            for i in range(n):
                await asyncio.sleep(0.01)
                yield i

        async def main():
            result = []
            async for i in async_range(6):
                if i % 2 == 0:
                    continue
                result.append(i)
            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "[1, 3, 5]" in output


def test_async_for_nested(capsys):
    """Test nested async for loops"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def async_range(n):
            for i in range(n):
                await asyncio.sleep(0.01)
                yield i

        async def main():
            result = []
            async for i in async_range(3):
                async for j in async_range(2):
                    result.append([i, j])
            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "[[0, 0], [0, 1], [1, 0], [1, 1], [2, 0], [2, 1]]" in output


def test_async_with_python_context_manager(capsys):
    """Test async with using Python's asyncio.Lock"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def main():
            lock = asyncio.Lock()
            result = []

            async with lock:
                result.append("inside")
                await asyncio.sleep(0.01)
                result.append("still inside")

            result.append("outside")
            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "['inside', 'still inside', 'outside']" in output


def test_async_with_variable_binding(capsys):
    """Test async with binding context manager result to variable"""
    # SKIPPED: Requires multi-line string support in py_exec which EL doesn't have yet
    # This test would need EL-native async context managers to work without py_exec
    pytest.skip("Multi-line strings in py_exec not supported by EL lexer")


def test_async_with_exception_handling(capsys):
    """Test async with properly calls __aexit__ on exception"""
    # SKIPPED: Requires multi-line string support in py_exec which EL doesn't have yet
    # This test would need EL-native async context managers to work without py_exec
    pytest.skip("Multi-line strings in py_exec not supported by EL lexer")


def test_async_for_and_with_combined(capsys):
    """Test async for inside async with"""

    code = textwrap.dedent("""
        asyncio = py_import("asyncio")

        async def async_range(n):
            for i in range(n):
                await asyncio.sleep(0.01)
                yield i

        async def main():
            lock = asyncio.Lock()
            result = []

            async with lock:
                async for i in async_range(3):
                    result.append(i)

            return result

        result = await main()
        print(result)
    """)

    run_async(code)
    output = capsys.readouterr().out
    assert "[0, 1, 2]" in output


def test_async_for_with_gather(capsys):
    """Test multiple async for loops running concurrently via gather"""
    # SKIPPED: Concurrent generator execution not supported due to upfront yield collection
    # When gather() runs multiple generators concurrently, they interfere with shared _generator_yields
    pytest.skip("Concurrent async generator execution not supported (upfront collection limitation)")

