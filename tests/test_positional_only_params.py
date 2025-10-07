"""
Tests for positional-only parameters (PEP 570)
Syntax: def func(pos_only1, pos_only2, /, regular_or_kw)
"""

import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    """Helper to run EL code and return the interpreter"""
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


class TestPositionalOnlyBasics:
    """Test basic positional-only parameter functionality"""

    def test_simple_positional_only(self):
        """Test function with positional-only parameters"""
        code = """
def func(a, b, /):
    return a + b

result = func(1, 2)
"""
        interp = run(code)
        assert interp.env.get("result") == 3

    def test_mixed_positional_and_regular(self):
        """Test function with both positional-only and regular params"""
        code = """
def func(pos_only, /, regular):
    return pos_only + regular

result = func(10, 20)
"""
        interp = run(code)
        assert interp.env.get("result") == 30

    def test_positional_only_with_keyword(self):
        """Test that positional-only params can't be passed as keywords"""
        code = """
def func(a, b, /):
    return a + b

result = func(a=1, b=2)  # This should raise an error
"""
        with pytest.raises(Exception) as exc_info:
            run(code)
        assert "positional-only" in str(exc_info.value).lower() or "cannot be passed" in str(exc_info.value).lower()

    def test_regular_param_as_keyword(self):
        """Test that regular params after / can be passed as keywords"""
        code = """
def func(a, /, b):
    return a + b

result = func(10, b=20)
"""
        interp = run(code)
        assert interp.env.get("result") == 30

    def test_multiple_positional_only(self):
        """Test function with multiple positional-only parameters"""
        code = """
def func(a, b, c, /, d):
    return a + b + c + d

result = func(1, 2, 3, 4)
"""
        interp = run(code)
        assert interp.env.get("result") == 10


class TestPositionalOnlyWithDefaults:
    """Test positional-only parameters with default values"""

    def test_positional_only_with_default(self):
        """Test positional-only param with default value"""
        code = """
def func(a, b=5, /):
    return a + b

result1 = func(10)
result2 = func(10, 3)
"""
        interp = run(code)
        assert interp.env.get("result1") == 15
        assert interp.env.get("result2") == 13

    def test_mixed_with_defaults(self):
        """Test mixed params with defaults"""
        code = """
def func(a, /, b=10, c=20):
    return a + b + c

result1 = func(5)
result2 = func(5, 15)
result3 = func(5, c=30)
"""
        interp = run(code)
        assert interp.env.get("result1") == 35
        assert interp.env.get("result2") == 40
        assert interp.env.get("result3") == 45


class TestPositionalOnlyEdgeCases:
    """Test edge cases and error conditions"""

    def test_all_positional_only(self):
        """Test function where all params are positional-only"""
        code = """
def func(a, b, c, /):
    return a * b * c

result = func(2, 3, 4)
"""
        interp = run(code)
        assert interp.env.get("result") == 24

    def test_positional_only_single_param(self):
        """Test single positional-only parameter"""
        code = """
def func(a, /):
    return a * 2

result = func(21)
"""
        interp = run(code)
        assert interp.env.get("result") == 42

    # Lambda test skipped - EL does not support lambda syntax
    # def test_positional_only_in_lambda(self):
    #     """Test positional-only in lambda functions"""
    #     code = """
    # f = lambda a, b, /: a + b
    # result = f(10, 20)
    # """
    #     interp = run(code)
    #     assert interp.env.get("result") == 30

    def test_positional_only_error_message(self):
        """Test error when passing positional-only as keyword"""
        code = """
def greet(name, /, greeting="Hello"):
    return greeting + " " + name

result = greet(name="Alice")  # Should fail
"""
        with pytest.raises(Exception) as exc_info:
            run(code)
        # Check that error mentions the parameter is positional-only
        error_msg = str(exc_info.value).lower()
        assert "positional" in error_msg or "cannot" in error_msg


class TestPositionalOnlyWithVarArgs:
    """Test positional-only with *args and **kwargs"""

    def test_positional_only_with_varargs(self):
        """Test positional-only params with *args"""
        code = """
def func(a, b, /, *args):
    return a + b + sum(args)

result = func(1, 2, 3, 4, 5)
"""
        interp = run(code)
        assert interp.env.get("result") == 15

    def test_positional_only_with_kwargs(self):
        """Test positional-only params with **kwargs"""
        code = """
def func(a, /, **kwargs):
    total = a
    for key in kwargs:
        total = total + kwargs[key]
    return total

result = func(10, x=5, y=3)
"""
        interp = run(code)
        assert interp.env.get("result") == 18


class TestPositionalOnlyInClasses:
    """Test positional-only parameters in class methods"""

    def test_method_with_positional_only(self):
        """Test instance method with positional-only params (note: self is implicit in EL)"""
        code = """
class Calculator:
    def add(a, b, /):
        return a + b

calc = Calculator()
result = calc.add(10, 20)
"""
        interp = run(code)
        assert interp.env.get("result") == 30

    def test_init_with_positional_only(self):
        """Test __init__ with positional-only params (note: self is implicit in EL)"""
        code = """
class Point:
    def __init__(x, y, /):
        self.x = x
        self.y = y

    def sum():
        return self.x + self.y

p = Point(3, 4)
result = p.sum()
"""
        interp = run(code)
        assert interp.env.get("result") == 7
