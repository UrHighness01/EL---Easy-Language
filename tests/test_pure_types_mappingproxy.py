"""Regression test: EL's pure_stdlib `types` module had no
MappingProxyType at all (Attribute 'MappingProxyType' not found).
Added a plain-EL read-only dict view to el/pure_stdlib/types.el,
rejecting mutation with TypeError like CPython's real mappingproxy.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_mappingproxy_reads_through_to_dict(monkeypatch):
    env = run("""
import types
mp = types.MappingProxyType({"a": 1})
r = mp["a"]
""", monkeypatch)
    assert env["r"] == 1


def test_mappingproxy_rejects_assignment(monkeypatch):
    env = run("""
import types
mp = types.MappingProxyType({"a": 1})
try:
    mp["b"] = 2
    r = "allowed"
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"


def test_mappingproxy_rejects_deletion(monkeypatch):
    env = run("""
import types
mp = types.MappingProxyType({"a": 1})
try:
    del mp["a"]
    r = "allowed"
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"


def test_mappingproxy_reflects_live_underlying_dict(monkeypatch):
    env = run("""
import types
d = {"a": 1}
mp = types.MappingProxyType(d)
d["b"] = 2
r = [mp["b"], len(mp), sorted(mp.keys())]
""", monkeypatch)
    assert env["r"] == [2, 2, ["a", "b"]]


def test_mappingproxy_contains_and_iteration(monkeypatch):
    env = run("""
import types
mp = types.MappingProxyType({"a": 1, "b": 2})
r = ["a" in mp, sorted(list(mp))]
""", monkeypatch)
    assert env["r"] == [True, ["a", "b"]]


def test_mappingproxy_get_and_copy(monkeypatch):
    env = run("""
import types
mp = types.MappingProxyType({"a": 1})
r = [mp.get("a"), mp.get("z", 9), mp.copy()]
""", monkeypatch)
    assert env["r"] == [1, 9, {"a": 1}]
