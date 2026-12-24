"""Tests for the FFI pickle module (el/stdlib/pickle.py)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_pickle_dumps_and_loads_list(monkeypatch):
    env = run("""
import pickle
data = pickle.dumps([1, 2, 3])
restored = pickle.loads(data)
""", monkeypatch)
    assert env['restored'] == [1, 2, 3]


def test_pickle_dumps_and_loads_dict(monkeypatch):
    env = run("""
import pickle
data = pickle.dumps({"a": 1, "b": 2})
restored = pickle.loads(data)
""", monkeypatch)
    assert env['restored'] == {"a": 1, "b": 2}


def test_pickle_dumps_produces_bytes(monkeypatch):
    env = run("""
import pickle
data = pickle.dumps([1])
r = isinstance(data, bytes)
""", monkeypatch)
    assert env['r'] is True
