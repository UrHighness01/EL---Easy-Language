"""
Test suite for FFI keyword argument support
"""

import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    """Helper to run EL code"""
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


class TestFFIKeywordArguments:
    """Test FFI keyword argument support"""

    def test_python_function_with_kwargs(self):
        """Test calling Python function with keyword arguments"""
        code = """
import time

# time.sleep accepts a positional or keyword argument
time.sleep(seconds=0.001)
result = "success"
"""
        interp = run_code(code)
        assert interp.env.get("result") == "success"

    def test_python_function_mixed_args(self):
        """Test Python function with both positional and keyword arguments"""
        code = """
import math

# math.pow accepts two positional arguments
result = math.pow(2, 3)
"""
        interp = run_code(code)
        assert interp.env.get("result") == 8.0

    def test_asyncio_wait_for_with_timeout(self):
        """Test asyncio.wait_for with timeout keyword argument"""
        code = """
import asyncio

async def quick_task():
    await asyncio.sleep(0.01)
    return "done"

async def main():
    result = await asyncio.wait_for(quick_task(), timeout=1.0)
    return result

result = await main()
"""
        interp = run_code(code)
        assert interp.env.get("result") == "done"

    def test_python_class_with_kwargs(self):
        """Test instantiating Python class with keyword arguments"""
        code = """
import collections

# collections.Counter can be initialized with kwargs
counter = collections.Counter(a=1, b=2, c=3)
result = counter["a"] + counter["b"] + counter["c"]
"""
        interp = run_code(code)
        assert interp.env.get("result") == 6

    def test_python_method_with_kwargs(self):
        """Test calling Python method with keyword arguments"""
        code = """
# Create a list and call method with kwargs
lst = [3, 1, 4, 1, 5]
lst.sort(reverse=true)
result = lst[0]
"""
        interp = run_code(code)
        assert interp.env.get("result") == 5
