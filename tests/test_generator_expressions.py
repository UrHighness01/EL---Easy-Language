"""Tests for generator expressions (genexpr): (expr for var in iterable)"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(src: str):
    """Helper to run code"""
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_simple_genexpr():
    """Test basic generator expression"""
    code = """
gen = (x * 2 for x in [1, 2, 3, 4, 5])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [2, 4, 6, 8, 10]


def test_genexpr_repr_does_not_leak_internal_class_name():
    """repr(genexpr) previously printed the interpreter's internal
    GenExprGenerator object repr (e.g. "<...GenExprGenerator object at
    0x...>") instead of Python's "<generator object <genexpr> at
    0x...>" format.
    """
    code = """
gen = (x for x in range(3))
r = repr(gen)
"""
    interp = run_code(code)
    r = interp.env.get("r")
    assert r.startswith("<generator object <genexpr> at 0x")
    assert "GenExprGenerator" not in r


def test_genexpr_with_condition():
    """Test generator expression with if condition"""
    code = """
gen = (x for x in range(10) if x % 2 == 0)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [0, 2, 4, 6, 8]


def test_genexpr_squares():
    """Test generator expression for squares"""
    code = """
gen = (x*x for x in range(5))
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [0, 1, 4, 9, 16]


def test_genexpr_strings():
    """Test generator expression with strings"""
    code = """
names = ["alice", "bob", "charlie"]
gen = (name.upper() for name in names)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == ["ALICE", "BOB", "CHARLIE"]


def test_genexpr_iteration():
    """Test iterating generator expression directly"""
    code = """
gen = (x + 1 for x in [1, 2, 3])
total = 0
for n in gen:
    total = total + n
    """
    interp = run_code(code)
    total = interp.env.get("total")
    assert total == 9  # 2 + 3 + 4


def test_genexpr_empty():
    """Test empty generator expression"""
    code = """
gen = (x for x in [])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == []


def test_genexpr_with_function_call():
    """Test generator expression with function calls"""
    code = """
def double(x):
    return x * 2

gen = (double(x) for x in [1, 2, 3])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [2, 4, 6]


def test_genexpr_nested_loops():
    """Test generator expression with multiple for clauses"""
    code = """
gen = (x + y for x in [1, 2] for y in [10, 20])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [11, 21, 12, 22]  # (1+10), (1+20), (2+10), (2+20)


def test_genexpr_nested_with_condition():
    """Test generator expression with multiple for and if"""
    code = """
gen = (x * y for x in [1, 2, 3] for y in [1, 2, 3] if x != y)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    # x=1: y=2 (2), y=3 (3)
    # x=2: y=1 (2), y=3 (6)
    # x=3: y=1 (3), y=2 (6)
    assert result == [2, 3, 2, 6, 3, 6]


def test_genexpr_as_argument():
    """Test passing generator expression as function argument"""
    code = """
# sum() should work with generator
result = sum((x*x for x in range(5)))
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == 30  # 0 + 1 + 4 + 9 + 16


def test_genexpr_tuple():
    """Test generator expression producing tuples"""
    code = """
gen = ((x, x*2) for x in [1, 2, 3])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [(1, 2), (2, 4), (3, 6)]


def test_genexpr_dict_keys():
    """Test generator expression over dictionary keys"""
    code = """
d = {"a": 1, "b": 2, "c": 3}
gen = (k.upper() for k in d)
result = list(gen)
result.sort()  # dict iteration order may vary
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == ["A", "B", "C"]


def test_genexpr_range():
    """Test generator expression with range"""
    code = """
gen = (i*3 for i in range(6))
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [0, 3, 6, 9, 12, 15]


def test_genexpr_filter_pattern():
    """Test generator expression as filter pattern"""
    code = """
data = [1, -2, 3, -4, 5, -6]
gen = (x for x in data if x > 0)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 3, 5]


def test_genexpr_map_pattern():
    """Test generator expression as map pattern"""
    code = """
data = [1, 2, 3, 4, 5]
gen = (x * 10 for x in data)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [10, 20, 30, 40, 50]


def test_genexpr_with_itertools():
    """Test generator expression with itertools"""
    code = """
import itertools

gen1 = (x for x in [1, 2, 3])
gen2 = (x for x in [4, 5, 6])
result = list(itertools.chain(gen1, gen2))
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 2, 3, 4, 5, 6]


def test_genexpr_complex_expression():
    """Test generator expression with complex expression"""
    code = """
gen = ((x**2 + x) / 2 for x in range(1, 6))
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    # x=1: (1+1)/2 = 1.0
    # x=2: (4+2)/2 = 3.0
    # x=3: (9+3)/2 = 6.0
    # x=4: (16+4)/2 = 10.0
    # x=5: (25+5)/2 = 15.0
    assert result == [1.0, 3.0, 6.0, 10.0, 15.0]


def test_genexpr_string_methods():
    """Test generator expression with string methods"""
    code = """
words = ["hello", "world", "python"]
gen = (w.capitalize() for w in words)
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == ["Hello", "World", "Python"]


def test_multiple_genexpr():
    """Test multiple generator expressions in same scope"""
    code = """
gen1 = (x for x in [1, 2, 3])
gen2 = (x*2 for x in [1, 2, 3])
result1 = list(gen1)
result2 = list(gen2)
    """
    interp = run_code(code)
    result1 = interp.env.get("result1")
    result2 = interp.env.get("result2")
    assert result1 == [1, 2, 3]
    assert result2 == [2, 4, 6]


def test_genexpr_with_builtin():
    """Test generator expression with builtin functions"""
    code = """
gen = (len(s) for s in ["a", "ab", "abc", "abcd"])
result = list(gen)
    """
    interp = run_code(code)
    result = interp.env.get("result")
    assert result == [1, 2, 3, 4]
