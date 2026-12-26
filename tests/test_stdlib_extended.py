from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
import json


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_sorted_basic_and_reverse_and_key():
    code = """
nums = [5, 3, 9, 1]
a = sorted(nums)
b = sorted(nums, reverse=true)

def by_len(s):
    return len(s)

words = ["pear", "fig", "banana", "kiwi"]
c = sorted(words, key=by_len)
"""
    interp = run(code)
    assert interp.env.get('a') == [1, 3, 5, 9]
    assert interp.env.get('b') == [9, 5, 3, 1]
    # sorted() is stable: "pear" and "kiwi" tie at length 4, so they
    # keep their original relative order (pear before kiwi), matching
    # real Python - this previously asserted the old, incorrect
    # alphabetical-tiebreak behavior ("kiwi" before "pear").
    assert interp.env.get('c') == ["fig", "pear", "kiwi", "banana"]


def test_map_and_filter_with_function():
    code = """
def double(x):
    return x * 2

def is_even(x):
    return x % 2 == 0

vals = [1,2,3,4]
m = map(double, vals)
f = filter(is_even, vals)
"""
    interp = run(code)
    assert list(interp.env.get('m')) == [2, 4, 6, 8]
    assert list(interp.env.get('f')) == [2, 4]


def test_read_json_write_json(tmp_path):
    path = (tmp_path / 'data.json').as_posix()
    code = f"""
obj = {{"a": 1, "b": [2,3]}}
write_json("{path}", obj)
back = read_json("{path}")
"""
    interp = run(code)
    assert interp.env.get('back') == {"a": 1, "b": [2, 3]}


def test_any_all_reduce_and_string_preds():
    code = """
def add(a, b):
    return a + b

vals = [0, 1, 2, 3]
r1 = any(vals)
r2 = all([1, 2, 3])
r3 = reduce(add, [1,2,3,4])
r4 = reduce(add, [1,2,3,4], 10)
s1 = startswith("hello", "he")
s2 = endswith("world", "ld")
"""
    interp = run(code)
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is True
    assert interp.env.get('r3') == 10
    assert interp.env.get('r4') == 20
    assert interp.env.get('s1') is True
    assert interp.env.get('s2') is True
