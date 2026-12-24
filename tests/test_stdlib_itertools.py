"""Tests for itertools stdlib module."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_chain():
    env = run("""
import itertools
result = []
for x in itertools.chain([1, 2], [3, 4], [5]):
    result = result + [x]
""")
    assert env["result"] == [1, 2, 3, 4, 5]


def test_product():
    env = run("""
import itertools
result = []
for p in itertools.product([1, 2], [3, 4]):
    result = result + [p]
""")
    assert env["result"] == [(1, 3), (1, 4), (2, 3), (2, 4)]


def test_permutations():
    env = run("""
import itertools
result = []
for p in itertools.permutations([1, 2, 3], 2):
    result = result + [p]
count = len(result)
""")
    assert env["count"] == 6


def test_combinations():
    env = run("""
import itertools
result = []
for c in itertools.combinations([1, 2, 3, 4], 2):
    result = result + [c]
count = len(result)
""")
    assert env["count"] == 6


def test_islice():
    env = run("""
import itertools
result = []
for x in itertools.islice([10, 20, 30, 40, 50], 3):
    result = result + [x]
""")
    assert env["result"] == [10, 20, 30]


def test_accumulate():
    env = run("""
import itertools
result = []
for x in itertools.accumulate([1, 2, 3, 4, 5]):
    result = result + [x]
""")
    assert env["result"] == [1, 3, 6, 10, 15]


def test_count():
    env = run("""
import itertools
result = []
for x in itertools.islice(itertools.count(10, 2), 5):
    result = result + [x]
""")
    assert env["result"] == [10, 12, 14, 16, 18]


def test_cycle():
    env = run("""
import itertools
result = []
for x in itertools.islice(itertools.cycle([1, 2, 3]), 7):
    result = result + [x]
""")
    assert env["result"] == [1, 2, 3, 1, 2, 3, 1]


def test_zip_longest():
    env = run("""
import itertools
result = []
for pair in itertools.zip_longest([1, 2, 3], [10, 20], fillvalue=0):
    result = result + [pair]
""")
    assert env["result"] == [(1, 10), (2, 20), (3, 0)]


def test_repeat():
    env = run("""
import itertools
result = []
for x in itertools.repeat(42, 3):
    result = result + [x]
""")
    assert env["result"] == [42, 42, 42]
