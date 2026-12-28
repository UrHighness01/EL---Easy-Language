"""Tests for enum_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_enum_create(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("Color", ["R", "G", "B"])
n = enum_utils.count(e)
""", monkeypatch)
    assert env["n"] == 3

def test_enum_has(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["A", "B"])
r1 = enum_utils.has(e, "A")
r2 = enum_utils.has(e, "Z")
""", monkeypatch)
    assert env["r1"] is True and env["r2"] is False

def test_enum_get(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["A", "B"])
v = enum_utils.get(e, "B")
""", monkeypatch)
    assert env["v"] == 1

def test_enum_name_of(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["A", "B"])
n = enum_utils.name_of(e, 0)
""", monkeypatch)
    assert env["n"] == "A"

def test_enum_names(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["A", "B"])
ns = enum_utils.names(e)
c = len(ns)
""", monkeypatch)
    assert env["c"] == 2

def test_enum_values(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["A", "B"])
vs = enum_utils.values(e)
c = len(vs)
""", monkeypatch)
    assert env["c"] == 2

def test_enum_name_of_distinguishes_value_types(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", [{"name": "A", "value": 1}, {"name": "B", "value": "1"}])
n_int = enum_utils.name_of(e, 1)
n_str = enum_utils.name_of(e, "1")
n_missing = enum_utils.name_of(e, 2)
""", monkeypatch)
    assert env["n_int"] == "A"
    assert env["n_str"] == "B"
    assert env["n_missing"] is None

def test_enum_has_get_does_not_coerce_names(monkeypatch):
    env = run("""import enum_utils
e = enum_utils.create("X", ["1", "Z"])
h_int = enum_utils.has(e, 1)
h_str = enum_utils.has(e, "1")
g_int = enum_utils.get(e, 1, "missing")
g_str = enum_utils.get(e, "1")
""", monkeypatch)
    assert env["h_int"] is False
    assert env["h_str"] is True
    assert env["g_int"] == "missing"
    assert env["g_str"] == 0
