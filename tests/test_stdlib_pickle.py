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


def test_pickle_round_trips_cyclic_el_instance(monkeypatch):
    # _to_pickleable threaded a `seen` parameter through its recursive
    # calls but never populated it, so a self-referential ELInstance
    # recursed until RecursionError instead of round-tripping like
    # Python's pickle does.
    env = run("""
import pickle

class Node:
    def __init__(v):
        self.val = v
        self.next = null

n = Node(1)
n.next = n
restored = pickle.loads(pickle.dumps(n))
cyclic = restored.next is restored
val = restored.val
""", monkeypatch)
    assert env['cyclic'] is True
    assert env['val'] == 1


def test_pickle_round_trips_cyclic_getstate(monkeypatch):
    env = run("""
import pickle

class StateNode:
    def __init__(v):
        self.v = v
        self.me = null
    def __getstate__():
        return {"v": self.v, "me": self.me}
    def __setstate__(state):
        self.v = state["v"]
        self.me = state["me"]

s = StateNode(4)
s.me = s
restored = pickle.loads(pickle.dumps(s))
cyclic = restored.me is restored
val = restored.v
""", monkeypatch)
    assert env['cyclic'] is True
    assert env['val'] == 4


def test_pickle_round_trips_cyclic_containers(monkeypatch):
    env = run("""
import pickle

items = [1]
items.append(items)
restored_items = pickle.loads(pickle.dumps(items))
items_cyclic = restored_items[1] is restored_items

mapping = {"k": 2}
mapping["self"] = mapping
restored_mapping = pickle.loads(pickle.dumps(mapping))
mapping_cyclic = restored_mapping["self"] is restored_mapping
""", monkeypatch)
    assert env['items_cyclic'] is True
    assert env['mapping_cyclic'] is True


def test_pickle_preserves_shared_reference_identity(monkeypatch):
    env = run("""
import pickle

class Box:
    def __init__(v):
        self.v = v

shared = Box(7)
pair = [shared, shared]
restored = pickle.loads(pickle.dumps(pair))
same = restored[0] is restored[1]
""", monkeypatch)
    assert env['same'] is True
