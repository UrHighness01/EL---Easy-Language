"""Tests for pure EL json module (json.el, wrapping pure_json.el) -
verified against Python's real json module (oracle)."""
from __future__ import annotations
import json as _oracle

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dumps_list_matches_oracle_spacing(monkeypatch):
    env = run("import json\nr = json.dumps([1, 2, 3])\n", monkeypatch)
    assert env["r"] == _oracle.dumps([1, 2, 3]) == "[1, 2, 3]"


def test_dumps_dict_matches_oracle_spacing(monkeypatch):
    env = run('import json\nr = json.dumps({"a": 1, "b": 2})\n', monkeypatch)
    assert env["r"] == _oracle.dumps({"a": 1, "b": 2}) == '{"a": 1, "b": 2}'


def test_dumps_empty_containers(monkeypatch):
    env = run("import json\nr = [json.dumps([]), json.dumps({})]\n", monkeypatch)
    assert env["r"] == [_oracle.dumps([]), _oracle.dumps({})] == ["[]", "{}"]


def test_dumps_nested_matches_oracle(monkeypatch):
    env = run('import json\nr = json.dumps({"a": [1, 2, {"b": true}], "c": null})\n', monkeypatch)
    oracle = _oracle.dumps({"a": [1, 2, {"b": True}], "c": None})
    assert env["r"] == oracle == '{"a": [1, 2, {"b": true}], "c": null}'


def test_dumps_string_escaping_matches_oracle(monkeypatch):
    env = run('import json\nr = json.dumps("hello \\"world\\"\\n")\n', monkeypatch)
    assert env["r"] == _oracle.dumps('hello "world"\n')


def test_loads_roundtrip(monkeypatch):
    env = run("""
import json
orig = {"a": [1, 2, {"b": true}], "c": null, "d": "text"}
s = json.dumps(orig)
r = json.loads(s)
""", monkeypatch)
    assert env["r"] == {"a": [1, 2, {"b": True}], "c": None, "d": "text"}


def test_loads_invalid_raises(monkeypatch):
    env = run("""
import json
caught = false
try:
    json.loads("not json {{{")
except Exception:
    caught = true
r = caught
""", monkeypatch)
    assert env["r"] is True


def test_dumps_with_indent(monkeypatch):
    env = run('import json\nr = json.dumps({"a": 1}, 2)\n', monkeypatch)
    assert env["r"] == _oracle.dumps({"a": 1}, indent=2)
