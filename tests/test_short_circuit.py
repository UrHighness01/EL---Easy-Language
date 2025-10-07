"""Tests for short-circuit evaluation of and/or operators"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    """Helper to run code and return interpreter"""
    interp = Interpreter()
    interp.current_file_name = "<test>"
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


class TestShortCircuitAnd:
    """Test short-circuit evaluation for 'and' operator"""

    def test_and_stops_on_false(self):
        """Test that 'and' doesn't evaluate right side when left is false"""
        code = """
called = []

def side_effect():
    called.append(1)
    return true

result = false and side_effect()
"""
        interp = run(code)
        assert interp.env.get("result") == False
        assert interp.env.get("called") == []  # side_effect not called

    def test_and_evaluates_both_on_true(self):
        """Test that 'and' evaluates both sides when left is true"""
        code = """
called = []

def side_effect():
    called.append(1)
    return true

result = true and side_effect()
"""
        interp = run(code)
        assert interp.env.get("result") == True
        assert interp.env.get("called") == [1]  # side_effect was called

    def test_and_with_index_check(self):
        """Test that 'and' prevents index errors through short-circuit"""
        code = """
data = [1, 2, 3]
i = 5
# This should NOT raise IndexError because i < len(data) is false
result = i < len(data) and data[i] > 0
"""
        interp = run(code)
        assert interp.env.get("result") == False

    def test_and_returns_first_falsy(self):
        """Test that 'and' returns the first falsy value"""
        code = """
result1 = 0 and 5
result2 = null and "hello"
result3 = "" and 42
"""
        interp = run(code)
        assert interp.env.get("result1") == 0
        assert interp.env.get("result2") is None
        assert interp.env.get("result3") == ""

    def test_and_returns_last_value_if_all_truthy(self):
        """Test that 'and' returns last value when all are truthy"""
        code = """
result1 = 5 and 10
result2 = "hello" and "world"
result3 = true and 42
"""
        interp = run(code)
        assert interp.env.get("result1") == 10
        assert interp.env.get("result2") == "world"
        assert interp.env.get("result3") == 42


class TestShortCircuitOr:
    """Test short-circuit evaluation for 'or' operator"""

    def test_or_stops_on_true(self):
        """Test that 'or' doesn't evaluate right side when left is true"""
        code = """
called = []

def side_effect():
    called.append(1)
    return false

result = true or side_effect()
"""
        interp = run(code)
        assert interp.env.get("result") == True
        assert interp.env.get("called") == []  # side_effect not called

    def test_or_evaluates_both_on_false(self):
        """Test that 'or' evaluates both sides when left is false"""
        code = """
called = []

def side_effect():
    called.append(1)
    return true

result = false or side_effect()
"""
        interp = run(code)
        assert interp.env.get("result") == True
        assert interp.env.get("called") == [1]  # side_effect was called

    def test_or_returns_first_truthy(self):
        """Test that 'or' returns the first truthy value"""
        code = """
result1 = 0 or 5
result2 = null or "hello"
result3 = "" or 42
"""
        interp = run(code)
        assert interp.env.get("result1") == 5
        assert interp.env.get("result2") == "hello"
        assert interp.env.get("result3") == 42

    def test_or_returns_last_value_if_all_falsy(self):
        """Test that 'or' returns last value when all are falsy"""
        code = """
result1 = 0 or false
result2 = null or ""
result3 = false or 0
"""
        interp = run(code)
        assert interp.env.get("result1") == False
        assert interp.env.get("result2") == ""
        assert interp.env.get("result3") == 0

    def test_or_with_default_value(self):
        """Test using 'or' for default values"""
        code = """
value = null
result = value or "default"
"""
        interp = run(code)
        assert interp.env.get("result") == "default"


class TestShortCircuitCombinations:
    """Test combinations of and/or with short-circuit behavior"""

    def test_and_or_chain(self):
        """Test chained and/or with short-circuit"""
        code = """
called = []

def f1():
    called.append("f1")
    return false

def f2():
    called.append("f2")
    return true

def f3():
    called.append("f3")
    return true

# f1() returns false, so f2() is not called, then or evaluates f3()
result = f1() and f2() or f3()
"""
        interp = run(code)
        assert interp.env.get("called") == ["f1", "f3"]  # f2 not called
        assert interp.env.get("result") == True

    def test_nested_with_ternary(self):
        """Test short-circuit in ternary expression"""
        code = """
x = 0
# If x is 0 (falsy), this would cause error if not short-circuit
result = x > 0 and 10 / x or "undefined"
"""
        interp = run(code)
        assert interp.env.get("result") == "undefined"

    def test_with_walrus_operator(self):
        """Test short-circuit doesn't prevent walrus assignment when evaluated"""
        code = """
# Walrus in right side of 'and' - should NOT execute
result1 = false and (a := 10)

# Walrus in right side of 'or' - should NOT execute
result2 = true or (b := 20)

# Walrus in left side always executes
result3 = (c := 30) and true
result4 = (d := 40) or false
"""
        interp = run(code)
        assert interp.env.get("result1") == False
        assert interp.env.get("result2") == True
        # a and b should not be defined
        try:
            interp.env.get("a")
            assert False, "Variable 'a' should not be defined"
        except:
            pass
        try:
            interp.env.get("b")
            assert False, "Variable 'b' should not be defined"
        except:
            pass
        # c and d should be defined
        assert interp.env.get("c") == 30
        assert interp.env.get("d") == 40

    def test_while_loop_short_circuit(self):
        """Test short-circuit in while loop prevents errors"""
        code = """
data = [1, 2, 3, 4, 5]
results = []
i = 0
while i < len(data):
    item = data[i]
    if item > 2 and item < 5:
        results.append(item)
    i = i + 1
"""
        interp = run(code)
        assert interp.env.get("results") == [3, 4]
