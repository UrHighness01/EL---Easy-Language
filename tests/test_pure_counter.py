"""Tests for pure EL counter module (counter.el)."""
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


def test_counter_basic(monkeypatch):
    env = run("""
import counter
c = counter.Counter(['a', 'b', 'a', 'c', 'a', 'b'])
ca = counter.get_count(c, 'a')
cb = counter.get_count(c, 'b')
cc = counter.get_count(c, 'c')
""", monkeypatch)
    assert env["ca"] == 3
    assert env["cb"] == 2
    assert env["cc"] == 1


def test_counter_increment(monkeypatch):
    env = run("""
import counter
c = counter.Counter([])
counter.increment(c, 'x')
counter.increment(c, 'x')
counter.increment(c, 'y')
cx = counter.get_count(c, 'x')
cy = counter.get_count(c, 'y')
""", monkeypatch)
    assert env["cx"] == 2
    assert env["cy"] == 1


def test_counter_total(monkeypatch):
    env = run("""
import counter
c = counter.Counter([1, 2, 2, 3, 3, 3])
t = counter.total(c)
""", monkeypatch)
    assert env["t"] == 6


def test_counter_most_common(monkeypatch):
    env = run("""
import counter
c = counter.Counter([1, 1, 2, 3, 3, 3])
mc = counter.most_common(c, 1)
top = mc[0][0]
""", monkeypatch)
    assert env["top"] == 3


def test_counter_update(monkeypatch):
    env = run("""
import counter
c = counter.Counter(['a', 'b'])
counter.update_counts(c, ['a', 'a', 'c'])
ca = counter.get_count(c, 'a')
cc = counter.get_count(c, 'c')
""", monkeypatch)
    assert env["ca"] == 3
    assert env["cc"] == 1


def test_counter_set_count(monkeypatch):
    env = run("""
import counter
c = counter.Counter([])
counter.set_count(c, 'z', 99)
v = counter.get_count(c, 'z')
""", monkeypatch)
    assert env["v"] == 99
