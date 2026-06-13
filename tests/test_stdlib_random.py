"""Tests for random stdlib module."""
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


def test_randint_range():
    env = run("""
import random
x = random.randint(1, 10)
""")
    assert 1 <= env["x"] <= 10


def test_random_float():
    env = run("""
import random
f = random.random()
""")
    assert 0.0 <= env["f"] < 1.0


def test_choice():
    env = run("""
import random
c = random.choice([10, 20, 30])
""")
    assert env["c"] in [10, 20, 30]


def test_randrange():
    env = run("""
import random
x = random.randrange(0, 100, 10)
""")
    assert env["x"] in range(0, 100, 10)


def test_uniform():
    env = run("""
import random
f = random.uniform(1.0, 2.0)
""")
    assert 1.0 <= env["f"] <= 2.0


def test_seed_reproducible():
    env = run("""
import random
random.seed(42)
a = random.randint(1, 1000)
random.seed(42)
b = random.randint(1, 1000)
same = a == b
""")
    assert env["same"] is True


def test_sample():
    env = run("""
import random
lst = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
s = random.sample(lst, 3)
count = len(s)
""")
    assert env["count"] == 3
    assert all(x in range(1, 11) for x in env["s"])
