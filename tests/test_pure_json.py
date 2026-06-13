"""Tests for pure EL JSON module (pure_json.el)."""
from __future__ import annotations
import json as _json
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


# ── dumps ─────────────────────────────────────────────────────────────────────

def test_dumps_string(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps('hello', null)
""", monkeypatch)
    assert env["s"] == '"hello"'


def test_dumps_number(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(42, null)
""", monkeypatch)
    assert env["s"] == "42"


def test_dumps_float(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(3.14, null)
""", monkeypatch)
    assert "3.14" in env["s"]


def test_dumps_bool_true(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(true, null)
""", monkeypatch)
    assert env["s"] == "true"


def test_dumps_bool_false(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(false, null)
""", monkeypatch)
    assert env["s"] == "false"


def test_dumps_null(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps(null, null)
""", monkeypatch)
    assert env["s"] == "null"


def test_dumps_list(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps([1, 2, 3], null)
""", monkeypatch)
    assert _json.loads(env["s"]) == [1, 2, 3]


def test_dumps_dict(monkeypatch):
    env = run("""
import pure_json
s = pure_json.dumps({'a': 1}, null)
""", monkeypatch)
    assert _json.loads(env["s"]) == {"a": 1}


def test_dumps_list_of_dicts(monkeypatch):
    env = run("""
import pure_json
lst = [{'x': 1}, {'x': 2}]
s = pure_json.dumps(lst, null)
""", monkeypatch)
    parsed = _json.loads(env["s"])
    assert parsed[0]["x"] == 1
    assert parsed[1]["x"] == 2


# ── loads ─────────────────────────────────────────────────────────────────────

def test_loads_string(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('"hello"')
""", monkeypatch)
    assert env["v"] == "hello"


def test_loads_number(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('42')
""", monkeypatch)
    assert env["v"] == 42


def test_loads_bool(monkeypatch):
    env = run("""
import pure_json
t = pure_json.loads('true')
f = pure_json.loads('false')
""", monkeypatch)
    assert env["t"] is True
    assert env["f"] is False


def test_loads_null(monkeypatch):
    env = run("""
import pure_json
v = pure_json.loads('null')
is_null = v == null
""", monkeypatch)
    assert env["is_null"] is True


def test_loads_list(monkeypatch):
    env = run("""
import pure_json
lst = pure_json.loads('[1, 2, 3]')
first = lst[0]
sz = len(lst)
""", monkeypatch)
    assert env["first"] == 1
    assert env["sz"] == 3


def test_loads_dict(monkeypatch):
    env = run("""
import pure_json
d = pure_json.loads('{"key": "val", "num": 99}')
v = d['key']
n = d['num']
""", monkeypatch)
    assert env["v"] == "val"
    assert env["n"] == 99


def test_round_trip(monkeypatch):
    env = run("""
import pure_json
original = {'name': 'EL', 'version': 2, 'active': true}
serialized = pure_json.dumps(original, null)
parsed = pure_json.loads(serialized)
name = parsed['name']
ver = parsed['version']
""", monkeypatch)
    assert env["name"] == "EL"
    assert env["ver"] == 2
