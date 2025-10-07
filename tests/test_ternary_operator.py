"""Tests for ternary/conditional expressions (value if condition else other_value)"""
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


class TestTernaryBasics:
    """Test basic ternary expression functionality"""

    def test_simple_true_condition(self):
        """Test ternary with true condition"""
        code = """
x = 10
result = "big" if x > 5 else "small"
"""
        interp = run(code)
        assert interp.env.get("result") == "big"

    def test_simple_false_condition(self):
        """Test ternary with false condition"""
        code = """
x = 3
result = "big" if x > 5 else "small"
"""
        interp = run(code)
        assert interp.env.get("result") == "small"

    def test_numeric_result(self):
        """Test ternary returning numbers"""
        code = """
age = 25
category = 1 if age < 18 else 2
"""
        interp = run(code)
        assert interp.env.get("category") == 2

    def test_in_assignment(self):
        """Test ternary in variable assignment"""
        code = """
score = 85
grade = "pass" if score >= 60 else "fail"
"""
        interp = run(code)
        assert interp.env.get("grade") == "pass"

    def test_in_function_call(self):
        """Test ternary as function argument"""
        code = """
def double(x):
    return x * 2

n = 5
result = double(10 if n > 3 else 5)
"""
        interp = run(code)
        assert interp.env.get("result") == 20

    def test_in_list(self):
        """Test ternary in list literal"""
        code = """
flag = true
items = [1, 2 if flag else 3, 4]
"""
        interp = run(code)
        assert interp.env.get("items") == [1, 2, 4]


class TestTernaryNesting:
    """Test nested and chained ternary expressions"""

    def test_nested_ternary(self):
        """Test nested ternary expressions"""
        code = """
x = 15
result = "small" if x < 10 else ("medium" if x < 20 else "large")
"""
        interp = run(code)
        assert interp.env.get("result") == "medium"

    def test_deeply_nested(self):
        """Test deeply nested ternary"""
        code = """
score = 75
grade = "F" if score < 60 else ("D" if score < 70 else ("C" if score < 80 else "B"))
"""
        interp = run(code)
        assert interp.env.get("grade") == "C"

    def test_ternary_in_both_branches(self):
        """Test ternary expressions in both branches"""
        code = """
x = 5
y = 10
result = (x * 2 if x > 3 else x) if y > 5 else (y * 2 if y > 3 else y)
"""
        interp = run(code)
        assert interp.env.get("result") == 10  # x * 2


class TestTernaryWithComplexExpressions:
    """Test ternary with complex expressions"""

    def test_with_arithmetic(self):
        """Test ternary with arithmetic expressions"""
        code = """
a = 5
b = 10
result = a + b if a < b else a - b
"""
        interp = run(code)
        assert interp.env.get("result") == 15

    def test_with_function_calls(self):
        """Test ternary with function calls in all parts"""
        code = """
def f(x):
    return x * 2

def g(x):
    return x + 10

n = 5
result = f(n) if n > 3 else g(n)
"""
        interp = run(code)
        assert interp.env.get("result") == 10

    def test_with_method_calls(self):
        """Test ternary with method calls"""
        code = """
s = "hello"
result = s.upper() if len(s) > 3 else s.lower()
"""
        interp = run(code)
        assert interp.env.get("result") == "HELLO"

    def test_with_list_comprehension(self):
        """Test ternary inside list comprehension"""
        code = """
nums = [1, 2, 3, 4, 5]
result = [x * 2 if x % 2 == 0 else x for x in nums]
"""
        interp = run(code)
        assert interp.env.get("result") == [1, 4, 3, 8, 5]

    def test_with_dict_access(self):
        """Test ternary with dictionary access"""
        code = """
d = {"a": 10, "b": 20}
key = "a"
result = d[key] if key in d else 0
"""
        interp = run(code)
        assert interp.env.get("result") == 10


class TestTernaryWithWalrus:
    """Test ternary combined with walrus operator"""

    def test_walrus_in_condition(self):
        """Test walrus in ternary condition"""
        code = """
result = "big" if (n := 10) > 5 else "small"
"""
        interp = run(code)
        assert interp.env.get("result") == "big"
        assert interp.env.get("n") == 10

    def test_walrus_in_true_branch(self):
        """Test walrus in true branch"""
        code = """
x = 10
result = (y := x * 2) if x > 5 else 0
"""
        interp = run(code)
        assert interp.env.get("result") == 20
        assert interp.env.get("y") == 20

    def test_walrus_in_false_branch(self):
        """Test walrus in false branch"""
        code = """
x = 3
result = 0 if x > 5 else (z := x + 10)
"""
        interp = run(code)
        assert interp.env.get("result") == 13
        assert interp.env.get("z") == 13


class TestTernaryEdgeCases:
    """Test edge cases and special scenarios"""

    def test_with_null_values(self):
        """Test ternary with null values"""
        code = """
x = null
result = "has value" if x else "no value"
"""
        interp = run(code)
        assert interp.env.get("result") == "no value"

    def test_with_boolean_values(self):
        """Test ternary with boolean conditions"""
        code = """
flag = true
result = "yes" if flag else "no"
"""
        interp = run(code)
        assert interp.env.get("result") == "yes"

    def test_with_string_condition(self):
        """Test ternary with string as condition"""
        code = """
s = "hello"
result = "has text" if s else "empty"
"""
        interp = run(code)
        assert interp.env.get("result") == "has text"

    def test_with_empty_string(self):
        """Test ternary with empty string condition"""
        code = """
s = ""
result = "has text" if s else "empty"
"""
        interp = run(code)
        assert interp.env.get("result") == "empty"

    def test_with_zero(self):
        """Test ternary with zero as condition"""
        code = """
n = 0
result = "nonzero" if n else "zero"
"""
        interp = run(code)
        assert interp.env.get("result") == "zero"

    def test_same_value_both_branches(self):
        """Test ternary where both branches return same value"""
        code = """
x = 5
result = 42 if x > 3 else 42
"""
        interp = run(code)
        assert interp.env.get("result") == 42

    def test_in_return_statement(self):
        """Test ternary in return statement"""
        code = """
def classify(x):
    return "positive" if x > 0 else "non-positive"

result = classify(5)
"""
        interp = run(code)
        assert interp.env.get("result") == "positive"
