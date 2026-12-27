"""Tests for pure EL text module (text.el)."""
from __future__ import annotations
import pytest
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


def test_upper(monkeypatch):
    env = run("""
import text
s = text.upper('hello world')
""", monkeypatch)
    assert env["s"] == "HELLO WORLD"


def test_lower(monkeypatch):
    env = run("""
import text
s = text.lower('HELLO WORLD')
""", monkeypatch)
    assert env["s"] == "hello world"


def test_strip(monkeypatch):
    env = run("""
import text
s = text.strip('  hello  ')
""", monkeypatch)
    assert env["s"] == "hello"


def test_lstrip(monkeypatch):
    env = run("""
import text
s = text.lstrip('   hello')
""", monkeypatch)
    assert env["s"] == "hello"


def test_rstrip(monkeypatch):
    env = run("""
import text
s = text.rstrip('hello   ')
""", monkeypatch)
    assert env["s"] == "hello"


def test_replace(monkeypatch):
    env = run("""
import text
s = text.replace('hello world', 'world', 'EL')
""", monkeypatch)
    assert env["s"] == "hello EL"


def test_split_default(monkeypatch):
    env = run("""
import text
parts = text.split('a b c')
""", monkeypatch)
    assert env["parts"] == ["a", "b", "c"]


def test_split_sep(monkeypatch):
    env = run("""
import text
parts = text.split('a,b,c', ',')
""", monkeypatch)
    assert env["parts"] == ["a", "b", "c"]


def test_join(monkeypatch):
    env = run("""
import text
s = text.join(['a', 'b', 'c'], ', ')
""", monkeypatch)
    assert env["s"] == "a, b, c"


def test_startswith(monkeypatch):
    env = run("""
import text
t = text.startswith('hello world', 'hello')
f = text.startswith('hello world', 'world')
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_endswith(monkeypatch):
    env = run("""
import text
t = text.endswith('hello world', 'world')
f = text.endswith('hello world', 'hello')
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_find(monkeypatch):
    env = run("""
import text
idx = text.find('hello world', 'world')
neg = text.find('hello world', 'xyz')
""", monkeypatch)
    assert env["idx"] == 6
    assert env["neg"] == -1


def test_count(monkeypatch):
    env = run("""
import text
n = text.count('abcabcabc', 'abc')
""", monkeypatch)
    assert env["n"] == 3


def test_title(monkeypatch):
    env = run("""
import text
s = text.title('hello')
""", monkeypatch)
    assert env["s"] == "Hello"


def test_center_odd_padding_bias_matches_python(monkeypatch):
    # Real Python's str.center gives the extra pad character to the left
    # when the margin and the target width are both odd, e.g.
    # "ab".center(5) == '  ab ', not ' ab  '.
    env = run("""
import text
a = text.center('ab', 5)
b = text.center('abc', 6)
c = text.center('abc', 7)
""", monkeypatch)
    assert env["a"] == "ab".center(5) == "  ab "
    assert env["b"] == "abc".center(6) == " abc  "
    assert env["c"] == "abc".center(7) == "  abc  "
