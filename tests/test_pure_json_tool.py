"""Tests for pure EL json_tool module (pure_stdlib/json_tool.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_merge(monkeypatch):
    env = run("""
import json_tool
a = {"x": 1}
b = {"y": 2}
r = json_tool.merge(a, b)
xv = r["x"]
yv = r["y"]
""", monkeypatch)
    assert env["xv"] == 1
    assert env["yv"] == 2


def test_flatten(monkeypatch):
    env = run("""
import json_tool
d = {"a": 1, "b": {"c": 2, "d": 3}}
r = json_tool.flatten(d, "")
has_ac = "a" in r
has_bc = "b.c" in r
""", monkeypatch)
    assert env["has_ac"] is True
    assert env["has_bc"] is True


def test_keys_count(monkeypatch):
    env = run("""
import json_tool
d = {"a": 1, "b": 2, "c": 3}
c = json_tool.keys_count(d)
""", monkeypatch)
    assert env["c"] == 3


def test_validate_valid(monkeypatch):
    env = run("""
import json_tool
v = json_tool.validate('{"a": 1}')
""", monkeypatch)
    assert env["v"] is True


def test_search(monkeypatch):
    env = run("""
import json_tool
d = {"name": "root", "items": {"name": "child", "val": 42}}
r = json_tool.search(d, "name")
count = len(r)
""", monkeypatch)
    assert env["count"] >= 2


def test_pretty_respects_indent(monkeypatch):
    env = run("""
import json_tool
d = {"a": 1, "b": [1, 2]}
p2 = json_tool.pretty(d, 2)
p_default = json_tool.pretty(d)
p0 = json_tool.pretty(d, 0)
""", monkeypatch)
    assert env["p2"] == '{\n  "a": 1,\n  "b": [\n    1,\n    2\n  ]\n}'
    assert env["p_default"] == env["p2"]
    assert "\n" not in env["p0"]
    assert env["p0"] == '{"a":1,"b":[1,2]}'
