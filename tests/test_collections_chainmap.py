"""Regression test: collections.ChainMap wasn't implemented at all
("Attribute 'ChainMap' not found").
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_chainmap_lookup_falls_through(monkeypatch):
    env = run("""
import collections
cm = collections.ChainMap({"a": 1}, {"b": 2})
ra = cm["a"]
rb = cm["b"]
""", monkeypatch)
    assert env["ra"] == 1
    assert env["rb"] == 2


def test_chainmap_first_map_shadows(monkeypatch):
    env = run("""
import collections
cm = collections.ChainMap({"a": 1}, {"a": 99})
r = cm["a"]
""", monkeypatch)
    assert env["r"] == 1


def test_chainmap_writes_go_to_first_map(monkeypatch):
    env = run("""
import collections
first = {}
second = {"a": 1}
cm = collections.ChainMap(first, second)
cm["b"] = 2
r_first = first
r_cm_b = cm["b"]
""", monkeypatch)
    assert env["r_first"] == {"b": 2}
    assert env["r_cm_b"] == 2


def test_chainmap_keys_dedup_in_order(monkeypatch):
    # Real Python's ChainMap.keys() iterates self.maps in *reverse*,
    # dict.update()-ing a key-only dict each time, so the last map's
    # keys come first - confirmed directly against real Python:
    # list(collections.ChainMap({"a": 1, "b": 2}, {"b": 99, "c":
    # 3}).keys()) == ["b", "c", "a"], not the simple forward-order
    # dedup this test previously (incorrectly) asserted.
    env = run("""
import collections
cm = collections.ChainMap({"a": 1, "b": 2}, {"b": 99, "c": 3})
r = cm.keys()
""", monkeypatch)
    assert env["r"] == ["b", "c", "a"]


def test_chainmap_default_empty(monkeypatch):
    env = run("""
import collections
cm = collections.ChainMap()
r = len(cm)
""", monkeypatch)
    assert env["r"] == 0
