"""Tests for pure EL itertools module (pure_itertools.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_chain(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.chain([[1, 2], [3, 4], [5]])
""", monkeypatch)
    assert env["result"] == [1, 2, 3, 4, 5]


def test_product(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.product([1, 2], ['a', 'b'])
count = len(result)
""", monkeypatch)
    assert env["count"] == 4


def test_combinations(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.combinations([1, 2, 3, 4], 2)
count = len(result)
""", monkeypatch)
    assert env["count"] == 6


def test_permutations(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.permutations([1, 2, 3], 2)
count = len(result)
""", monkeypatch)
    assert env["count"] == 6


def test_islice(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.islice([10, 20, 30, 40, 50], 1, 4)
""", monkeypatch)
    assert env["result"] == [20, 30, 40]


def test_flatten(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.flatten([[1, 2], [3, [4, 5]]])
""", monkeypatch)
    assert env["result"] == [1, 2, 3, [4, 5]]


def test_take(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.take([1, 2, 3, 4, 5], 3)
""", monkeypatch)
    assert env["result"] == [1, 2, 3]


def test_drop(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.drop([1, 2, 3, 4, 5], 2)
""", monkeypatch)
    assert env["result"] == [3, 4, 5]


def test_unique(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.unique([1, 2, 2, 3, 1, 4, 3])
""", monkeypatch)
    assert env["result"] == [1, 2, 3, 4]


def test_zip_lists(monkeypatch):
    env = run("""
import pure_itertools
result = pure_itertools.zip_lists([1, 2, 3], ['a', 'b', 'c'])
first = result[0]
""", monkeypatch)
    assert env["first"] == {"first": 1, "second": "a"}
