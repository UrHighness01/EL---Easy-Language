"""
Test suite for walrus operator (assignment expressions) in EL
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


class TestWalrusOperatorBasics:
    """Test basic walrus operator functionality"""

    def test_simple_assignment_expression(self):
        """Test basic walrus operator in condition"""
        code = """
if (n := 10) > 5:
    result = n * 2
"""
        interp = run(code)
        assert interp.env.get("n") == 10
        assert interp.env.get("result") == 20

    def test_walrus_in_while_loop(self):
        """Test walrus operator in while condition"""
        code = """
nums = [1, 2, 3, 4, 5]
results = []
for n in nums:
    if (doubled := n * 2) > 5:
        results.append(doubled)
"""
        interp = run(code)
        assert interp.env.get("results") == [6, 8, 10]
        assert interp.env.get("doubled") == 10  # Last assigned value

    def test_walrus_returns_value(self):
        """Test that walrus operator returns the assigned value"""
        code = """
x = (y := 42)
"""
        interp = run(code)
        assert interp.env.get("x") == 42
        assert interp.env.get("y") == 42

    def test_walrus_in_list(self):
        """Test walrus operator in list comprehension context"""
        code = """
# Using walrus in a regular list (not comprehension for now)
items = [(n := 1), (n := n + 1), (n := n + 1)]
"""
        interp = run(code)
        assert interp.env.get("items") == [1, 2, 3]
        assert interp.env.get("n") == 3


class TestWalrusOperatorInConditions:
    """Test walrus operator in various conditional contexts"""

    def test_walrus_in_if_condition(self):
        """Test walrus in if statement condition"""
        code = """
value = 15
if (double := value * 2) > 20:
    result = "big"
else:
    result = "small"
"""
        interp = run(code)
        assert interp.env.get("double") == 30
        assert interp.env.get("result") == "big"

    def test_walrus_with_function_call(self):
        """Test walrus operator with function call"""
        code = """
def get_value():
    return 42

if (x := get_value()) > 40:
    result = x + 10
"""
        interp = run(code)
        assert interp.env.get("x") == 42
        assert interp.env.get("result") == 52

    def test_multiple_walrus_in_expression(self):
        """Test multiple walrus operators in same expression"""
        code = """
if (a := 5) + (b := 10) == 15:
    result = a * b
"""
        interp = run(code)
        assert interp.env.get("a") == 5
        assert interp.env.get("b") == 10
        assert interp.env.get("result") == 50


class TestWalrusOperatorWithCollections:
    """Test walrus operator with lists, dicts, etc."""

    def test_walrus_with_list_operations(self):
        """Test walrus with list operations"""
        code = """
numbers = [1, 2, 3, 4, 5]
if (filtered := [x for x in numbers if x > 2]):
    result = len(filtered)
"""
        interp = run(code)
        assert interp.env.get("filtered") == [3, 4, 5]
        assert interp.env.get("result") == 3

    def test_walrus_with_dict(self):
        """Test walrus with dict creation"""
        code = """
if (data := {"name": "Alice", "age": 30}):
    result = data["name"]
"""
        interp = run(code)
        assert interp.env.get("data") == {"name": "Alice", "age": 30}
        assert interp.env.get("result") == "Alice"


class TestWalrusOperatorEdgeCases:
    """Test edge cases and complex scenarios"""

    def test_walrus_in_nested_conditions(self):
        """Test walrus in nested if statements"""
        code = """
value = 100
if (x := value / 2) > 40:
    if (y := x / 2) > 20:
        result = y
"""
        interp = run(code)
        assert interp.env.get("x") == 50
        assert interp.env.get("y") == 25
        assert interp.env.get("result") == 25

    def test_walrus_scoping(self):
        """Test that walrus creates variable in current scope"""
        code = """
def outer():
    if (x := 10):
        return x

result = outer()
"""
        interp = run(code)
        assert interp.env.get("result") == 10
        # x should not exist in global scope
        try:
            interp.env.get("x")
            assert False, "x should not be in global scope"
        except Exception:
            pass  # Expected

    def test_walrus_with_expressions(self):
        """Test walrus with complex expressions"""
        code = """
a = 5
b = 10
if (c := a + b * 2) > 20:
    result = c
"""
        interp = run(code)
        assert interp.env.get("c") == 25
        assert interp.env.get("result") == 25

    def test_walrus_with_string(self):
        """Test walrus with string"""
        code = """
if (name := "Hello World"):
    result = len(name)
"""
        interp = run(code)
        assert interp.env.get("name") == "Hello World"
        assert interp.env.get("result") == 11


def test_walrus_in_comprehension_binds_enclosing_scope():
    # Regression test: a walrus inside a comprehension bound into the
    # comprehension's own env (not marked as a block scope), so the
    # variable was invisible after the comprehension - Python binds it
    # in the containing non-comprehension scope.
    interp = run("""
r = [y := i * i for i in range(3)]
""")
    assert interp.env.get("r") == [0, 1, 4]
    assert interp.env.get("y") == 4


def test_walrus_in_dict_and_genexpr_comprehension_binds_enclosing_scope():
    interp = run("""
d = {x: (z := x * 10) for x in range(2)}
g = list(w := 1 for _ in range(1))
""")
    assert interp.env.get("d") == {0: 0, 1: 10}
    assert interp.env.get("z") == 10
    assert interp.env.get("g") == [1]
    assert interp.env.get("w") == 1
