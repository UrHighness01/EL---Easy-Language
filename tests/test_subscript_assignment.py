"""Tests for subscript assignment feature."""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL


def run(code: str):
    """Helper to run EL code and return interpreter."""
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


class TestListSubscriptAssignment:
    """Test subscript assignment with lists."""

    def test_list_simple_assignment(self):
        """Test basic list element assignment."""
        code = """
lst = [1, 2, 3]
lst[0] = 99
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [99, 2, 3]

    def test_list_middle_assignment(self):
        """Test assignment to middle element."""
        code = """
lst = [10, 20, 30, 40, 50]
lst[2] = 99
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [10, 20, 99, 40, 50]

    def test_list_negative_index_assignment(self):
        """Test assignment using negative index."""
        code = """
lst = [1, 2, 3, 4, 5]
lst[-1] = 99
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [1, 2, 3, 4, 99]

    def test_list_negative_index_first(self):
        """Test assignment to first element with negative index."""
        code = """
lst = [1, 2, 3]
lst[-3] = 99
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [99, 2, 3]

    def test_list_expression_as_value(self):
        """Test assigning expression result to list element."""
        code = """
lst = [1, 2, 3]
lst[1] = 10 + 20
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [1, 30, 3]

    def test_list_expression_as_index(self):
        """Test using expression as index."""
        code = """
lst = [1, 2, 3, 4, 5]
i = 2
lst[i + 1] = 99
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [1, 2, 3, 99, 5]

    def test_list_nested_assignment(self):
        """Test assignment to nested list."""
        code = """
matrix = [[1, 2], [3, 4], [5, 6]]
matrix[1][0] = 99
matrix
"""
        interp = run(code)
        result = interp.env.get('matrix')
        assert result == [[1, 2], [99, 4], [5, 6]]

    def test_list_deeply_nested_assignment(self):
        """Test assignment to deeply nested structure."""
        code = """
data = [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]
data[0][1][1] = 99
data
"""
        interp = run(code)
        result = interp.env.get('data')
        assert result == [[[1, 2], [3, 99]], [[5, 6], [7, 8]]]


class TestDictSubscriptAssignment:
    """Test subscript assignment with dictionaries."""

    def test_dict_simple_assignment(self):
        """Test basic dictionary value assignment."""
        code = """
d = {"a": 1, "b": 2}
d["a"] = 99
d
"""
        interp = run(code)
        result = interp.env.get('d')
        assert result == {"a": 99, "b": 2}

    def test_dict_new_key_assignment(self):
        """Test adding new key to dictionary."""
        code = """
d = {"a": 1}
d["b"] = 2
d
"""
        interp = run(code)
        result = interp.env.get('d')
        assert result == {"a": 1, "b": 2}

    def test_dict_integer_key(self):
        """Test dictionary with integer key."""
        code = """
d = {1: "one", 2: "two"}
d[1] = "ONE"
d
"""
        interp = run(code)
        result = interp.env.get('d')
        assert result == {1: "ONE", 2: "two"}

    def test_dict_expression_as_key(self):
        """Test using expression as dictionary key."""
        code = """
d = {"key1": 1, "key2": 2}
prefix = "key"
d[prefix + "1"] = 99
d
"""
        interp = run(code)
        result = interp.env.get('d')
        assert result == {"key1": 99, "key2": 2}

    def test_dict_nested_assignment(self):
        """Test assignment to nested dictionary."""
        code = """
data = {"outer": {"inner": 1}}
data["outer"]["inner"] = 99
data
"""
        interp = run(code)
        result = interp.env.get('data')
        assert result == {"outer": {"inner": 99}}

    def test_dict_mixed_nested_assignment(self):
        """Test assignment to dict inside list inside dict."""
        code = """
data = {"items": [{"name": "item1"}, {"name": "item2"}]}
data["items"][1]["name"] = "ITEM2"
data
"""
        interp = run(code)
        result = interp.env.get('data')
        assert result == {"items": [{"name": "item1"}, {"name": "ITEM2"}]}


class TestSubscriptAssignmentEdgeCases:
    """Test edge cases and error conditions."""

    def test_assign_to_tuple_fails(self):
        """Test that assigning to tuple element raises a catchable TypeError,
        matching real Python's 'tuple' object does not support item
        assignment (previously an uncatchable RuntimeErrorEL)."""
        code = """
t = (1, 2, 3)
t[0] = 99
"""
        with pytest.raises(RuntimeErrorEL, match="does not support item assignment"):
            run(code)

    def test_assign_to_string_fails(self):
        """Test that assigning to string character raises a catchable
        TypeError, matching real Python's 'str' object does not support
        item assignment (previously an uncatchable RuntimeErrorEL)."""
        code = """
s = "hello"
s[0] = "H"
"""
        with pytest.raises(RuntimeErrorEL, match="does not support item assignment"):
            run(code)

    def test_index_out_of_range(self):
        """Test that out of range index raises error."""
        code = """
lst = [1, 2, 3]
lst[10] = 99
"""
        with pytest.raises(IndexError):
            run(code)

    def test_assign_to_non_subscriptable(self):
        """Test assigning to non-subscriptable type."""
        code = """
x = 42
x[0] = 1
"""
        with pytest.raises(RuntimeErrorEL, match="does not support item assignment"):
            run(code)

    def test_multiple_assignments_same_index(self):
        """Test multiple assignments to same index."""
        code = """
lst = [1, 2, 3]
lst[0] = 10
lst[0] = 20
lst[0] = 30
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [30, 2, 3]

    def test_assignment_with_variable_index(self):
        """Test assignment using variable as index."""
        code = """
lst = [1, 2, 3, 4, 5]
for i in range(len(lst)):
    lst[i] = lst[i] * 2
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [2, 4, 6, 8, 10]

    def test_swap_using_subscript_assignment(self):
        """Test swapping elements using subscript assignment."""
        code = """
lst = [1, 2, 3, 4, 5]
temp = lst[0]
lst[0] = lst[4]
lst[4] = temp
lst
"""
        interp = run(code)
        result = interp.env.get('lst')
        assert result == [5, 2, 3, 4, 1]


class TestSubscriptAssignmentWithFunctions:
    """Test subscript assignment in function contexts."""

    def test_modify_list_in_function(self):
        """Test modifying list inside function."""
        code = """
def modify(lst):
    lst[0] = 99
    return lst

result = modify([1, 2, 3])
result
"""
        interp = run(code)
        result = interp.env.get('result')
        assert result == [99, 2, 3]

    def test_modify_dict_in_function(self):
        """Test modifying dictionary inside function."""
        code = """
def set_value(d, key, value):
    d[key] = value
    return d

d = {"a": 1}
result = set_value(d, "b", 2)
result
"""
        interp = run(code)
        result = interp.env.get('result')
        assert result == {"a": 1, "b": 2}

    def test_build_list_with_assignment(self):
        """Test building list using subscript assignment."""
        code = """
def build_range(n):
    lst = [0] * n
    for i in range(n):
        lst[i] = i + 1
    return lst

result = build_range(5)
result
"""
        interp = run(code)
        result = interp.env.get('result')
        assert result == [1, 2, 3, 4, 5]
