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


def test_pickle_round_trips_el_class_instance(monkeypatch):
    # Regression: pickle.dumps/loads went through the generic FFI
    # argument conversion (el_to_python), which reduces any ELInstance
    # to a bare dict of its fields before pickle.dumps ever sees it -
    # so round-tripping a class instance silently lost its class
    # identity and came back as a plain dict instead of an instance.
    env = run("""
import pickle

class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(5, 6)
data = pickle.dumps(p)
restored = pickle.loads(data)
same_class = restored.__class__.__name__ == "Point"
x = restored.x
y = restored.y
""", monkeypatch)
    assert env['same_class'] is True
    assert env['x'] == 5
    assert env['y'] == 6


def test_pickle_round_trips_nested_el_instances(monkeypatch):
    env = run("""
import pickle

class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

class Container:
    def __init__(items):
        self.items = items

c = Container([Point(1, 2), Point(3, 4)])
data = pickle.dumps(c)
restored = pickle.loads(data)
r = [restored.items[0].x, restored.items[0].y, restored.items[1].x, restored.items[1].y]
""", monkeypatch)
    assert env['r'] == [1, 2, 3, 4]
