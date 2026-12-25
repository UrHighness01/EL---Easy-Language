"""Tests for the pure EL types module (types.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_simplenamespace_attribute_access(monkeypatch):
    env = run("""
import types
ns = types.SimpleNamespace(a=1, b=2)
a_val = ns.a
b_val = ns.b
""", monkeypatch)
    assert env["a_val"] == 1
    assert env["b_val"] == 2


def test_simplenamespace_mutation_and_repr(monkeypatch):
    env = run("""
import types
ns = types.SimpleNamespace(a=1, b=2)
ns.c = 3
r = repr(ns)
v = vars(ns)
""", monkeypatch)
    assert env["r"] == "namespace(a=1, b=2, c=3)"
    assert env["v"] == {"a": 1, "b": 2, "c": 3}


def test_simplenamespace_equality(monkeypatch):
    env = run("""
import types
ns1 = types.SimpleNamespace(a=1, b=2)
ns2 = types.SimpleNamespace(a=1, b=2)
ns3 = types.SimpleNamespace(a=1, b=3)
eq_result = ns1 == ns2
ne_result = ns1 == ns3
""", monkeypatch)
    assert env["eq_result"] is True
    assert env["ne_result"] is False
