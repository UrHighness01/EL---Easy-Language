"""Tests for dict union operator | and |= (Python 3.9+)"""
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


class TestDictUnionBasics:
    """Test basic dict union operator functionality"""

    def test_simple_union(self):
        """Test basic dict union with |"""
        code = """
d1 = {"a": 1, "b": 2}
d2 = {"c": 3, "d": 4}
result = d1 | d2
"""
        interp = run(code)
        assert interp.env.get("result") == {"a": 1, "b": 2, "c": 3, "d": 4}

    def test_union_overwrites_keys(self):
        """Test that right dict overwrites left dict keys"""
        code = """
d1 = {"a": 1, "b": 2}
d2 = {"b": 20, "c": 3}
result = d1 | d2
"""
        interp = run(code)
        assert interp.env.get("result") == {"a": 1, "b": 20, "c": 3}

    def test_union_empty_dicts(self):
        """Test union with empty dicts"""
        code = """
d1 = {}
d2 = {"a": 1}
result1 = d1 | d2
result2 = d2 | d1
result3 = d1 | {}
"""
        interp = run(code)
        assert interp.env.get("result1") == {"a": 1}
        assert interp.env.get("result2") == {"a": 1}
        assert interp.env.get("result3") == {}

    def test_union_preserves_originals(self):
        """Test that union creates new dict, doesn't modify originals"""
        code = """
d1 = {"a": 1}
d2 = {"b": 2}
result = d1 | d2
# Originals should be unchanged
"""
        interp = run(code)
        assert interp.env.get("d1") == {"a": 1}
        assert interp.env.get("d2") == {"b": 2}
        assert interp.env.get("result") == {"a": 1, "b": 2}

    def test_union_with_various_types(self):
        """Test dict union with various value types"""
        code = """
d1 = {"str": "hello", "num": 42}
d2 = {"bool": true, "null": null}
result = d1 | d2
"""
        interp = run(code)
        assert interp.env.get("result") == {"str": "hello", "num": 42, "bool": True, "null": None}


class TestDictUnionAugmented:
    """Test augmented assignment |= operator"""

    def test_simple_augmented_union(self):
        """Test basic |= operator"""
        code = """
d = {"a": 1, "b": 2}
d |= {"c": 3, "d": 4}
"""
        interp = run(code)
        assert interp.env.get("d") == {"a": 1, "b": 2, "c": 3, "d": 4}

    def test_augmented_overwrites_keys(self):
        """Test that |= overwrites existing keys"""
        code = """
d = {"a": 1, "b": 2}
d |= {"b": 20, "c": 3}
"""
        interp = run(code)
        assert interp.env.get("d") == {"a": 1, "b": 20, "c": 3}

    def test_augmented_with_empty(self):
        """Test |= with empty dict"""
        code = """
d = {"a": 1}
d |= {}
"""
        interp = run(code)
        assert interp.env.get("d") == {"a": 1}

    def test_augmented_multiple_times(self):
        """Test multiple |= operations"""
        code = """
d = {"a": 1}
d |= {"b": 2}
d |= {"c": 3}
d |= {"d": 4}
"""
        interp = run(code)
        assert interp.env.get("d") == {"a": 1, "b": 2, "c": 3, "d": 4}


class TestDictUnionChaining:
    """Test chaining multiple dict unions"""

    def test_multiple_unions(self):
        """Test chaining multiple | operations"""
        code = """
d1 = {"a": 1}
d2 = {"b": 2}
d3 = {"c": 3}
result = d1 | d2 | d3
"""
        interp = run(code)
        assert interp.env.get("result") == {"a": 1, "b": 2, "c": 3}

    def test_chained_overwrites(self):
        """Test that rightmost dict wins in chain"""
        code = """
d1 = {"x": 1}
d2 = {"x": 2}
d3 = {"x": 3}
result = d1 | d2 | d3
"""
        interp = run(code)
        assert interp.env.get("result") == {"x": 3}

    def test_mixed_empty_and_filled(self):
        """Test chain with mix of empty and filled dicts"""
        code = """
result = {} | {"a": 1} | {} | {"b": 2}
"""
        interp = run(code)
        assert interp.env.get("result") == {"a": 1, "b": 2}


class TestDictUnionComplexScenarios:
    """Test complex usage scenarios"""

    def test_union_in_function_call(self):
        """Test dict union as function argument"""
        code = """
def merge_config(config):
    return config["db"] + ":" + str(config["port"])

defaults = {"db": "localhost", "port": 5432}
overrides = {"port": 3000}
result = merge_config(defaults | overrides)
"""
        interp = run(code)
        # Test that the union was applied and the result is correct (overrides port)
        assert interp.env.get("result") == "localhost:3000"

        # Also test that it preserves dict keys
        code = """
def merge_config(config):
    return len(config)

defaults = {"db": "localhost", "port": 5432}
overrides = {"port": 3000}
result = merge_config(defaults | overrides)
"""
        interp = run(code)
        assert interp.env.get("result") == 2

    def test_union_in_list_comprehension(self):
        """Test dict union in list comprehension"""
        code = """
base = {"x": 0}
increments = [{"x": 1}, {"x": 2}, {"x": 3}]
result = [base | inc for inc in increments]
"""
        interp = run(code)
        assert interp.env.get("result") == [{"x": 1}, {"x": 2}, {"x": 3}]

    def test_union_with_nested_dicts(self):
        """Test union with nested dictionary values"""
        code = """
d1 = {"outer": {"inner": 1}}
d2 = {"outer": {"inner": 2}}
result = d1 | d2
"""
        interp = run(code)
        # Union is shallow - nested dicts are replaced, not merged
        assert interp.env.get("result") == {"outer": {"inner": 2}}

    def test_union_in_ternary(self):
        """Test dict union in ternary expression"""
        code = """
defaults = {"a": 1}
custom = {"b": 2}
use_custom = true
result = (defaults | custom) if use_custom else defaults
"""
        interp = run(code)
        assert interp.env.get("result") == {"a": 1, "b": 2}

    def test_union_with_walrus(self):
        """Test dict union with walrus operator"""
        code = """
if (merged := {"a": 1} | {"b": 2}):
    result = merged["b"]
"""
        interp = run(code)
        assert interp.env.get("merged") == {"a": 1, "b": 2}
        assert interp.env.get("result") == 2


class TestSetUnion:
    """Test that | also works for sets"""

    def test_set_union(self):
        """Test | operator with sets"""
        code = """
s1 = {1, 2, 3}
s2 = {3, 4, 5}
result = s1 | s2
"""
        interp = run(code)
        assert interp.env.get("result") == {1, 2, 3, 4, 5}

    def test_set_augmented_union(self):
        """Test |= with sets"""
        code = """
s = {1, 2}
s |= {2, 3}
"""
        interp = run(code)
        assert interp.env.get("s") == {1, 2, 3}
