"""Tests for the pure EL tomllib module (pure_stdlib/tomllib.el).

Regression test: tomllib (real Python's read-only stdlib TOML module,
3.11+) wasn't implemented at all ("Module 'tomllib' not found"), despite
this project already having its own full TOML parser in toml.el.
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


def test_loads(monkeypatch):
    env = run("""
import tomllib
data = tomllib.loads('''
[section]
key = "value"
num = 42
arr = [1, 2, 3]
''')
""", monkeypatch)
    assert env["data"] == {"section": {"key": "value", "num": 42, "arr": [1, 2, 3]}}


def test_load_from_file_like_object(monkeypatch):
    env = run("""
import tomllib
import io
buf = io.StringIO("x = 1\\ny = 2\\n")
data = tomllib.load(buf)
""", monkeypatch)
    assert env["data"] == {"x": 1, "y": 2}
