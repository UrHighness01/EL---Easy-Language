"""Tests for pure EL copy module (copy.el) - verified against Python's
real copy module (oracle) for plain values, plus EL-class-instance
behavior that the FFI module couldn't support correctly (it flattens
an ELInstance into a bare dict when crossing the Python FFI boundary,
losing its class and dunders entirely)."""
from __future__ import annotations
import copy as _oracle

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_deepcopy_list_is_independent(monkeypatch):
    env = run("""
import copy
a = [1, [2, 3]]
b = copy.deepcopy(a)
b[1].append(4)
r = [a, b]
""", monkeypatch)
    a = [1, [2, 3]]
    b = _oracle.deepcopy(a)
    b[1].append(4)
    assert env["r"] == [a, b] == [[1, [2, 3]], [1, [2, 3, 4]]]


def test_shallow_copy_list_is_different_object_same_value(monkeypatch):
    env = run("""
import copy
a = [1, 2]
b = copy.copy(a)
r = [a is b, a == b]
""", monkeypatch)
    assert env["r"] == [False, True]


def test_shallow_copy_list_shares_nested_objects(monkeypatch):
    env = run("""
import copy
a = [1, [2, 3]]
b = copy.copy(a)
b[1].append(4)
r = a
""", monkeypatch)
    a = [1, [2, 3]]
    b = _oracle.copy(a)
    b[1].append(4)
    assert env["r"] == a == [1, [2, 3, 4]]


def test_deepcopy_dict_matches_oracle(monkeypatch):
    env = run("""
import copy
a = {"x": [1, 2], "y": 5}
b = copy.deepcopy(a)
b["x"].append(3)
r = [a, b]
""", monkeypatch)
    a = {"x": [1, 2], "y": 5}
    b = _oracle.deepcopy(a)
    b["x"].append(3)
    assert env["r"] == [a, b]


def test_deepcopy_el_instance_preserves_eq_dunder(monkeypatch):
    env = run("""
import copy
class N:
    def __init__(v):
        self.v = v
    def __eq__(o):
        return self.v == o.v
n = copy.deepcopy(N(5))
r = n == N(5)
""", monkeypatch)
    assert env["r"] is True


def test_shallow_copy_el_instance_is_distinct_object(monkeypatch):
    env = run("""
import copy
class N:
    def __init__(v):
        self.v = v
n1 = N(5)
n2 = copy.copy(n1)
r = [n1 is n2, n1.v, n2.v]
""", monkeypatch)
    assert env["r"] == [False, 5, 5]


def test_deepcopy_el_instance_nested_fields_are_independent(monkeypatch):
    env = run("""
import copy
class Box:
    def __init__(items):
        self.items = items
b1 = Box([1, 2, 3])
b2 = copy.deepcopy(b1)
b2.items.append(4)
r = [b1.items, b2.items]
""", monkeypatch)
    assert env["r"] == [[1, 2, 3], [1, 2, 3, 4]]


def test_shallow_copy_el_instance_shares_nested_fields(monkeypatch):
    env = run("""
import copy
class Box:
    def __init__(items):
        self.items = items
b1 = Box([1, 2, 3])
b2 = copy.copy(b1)
b2.items.append(4)
r = b1.items
""", monkeypatch)
    assert env["r"] == [1, 2, 3, 4]


def test_deepcopy_threads_memo_into_custom_deepcopy(monkeypatch):
    """copy.deepcopy(x, memo) previously only accepted one argument, so a
    custom __deepcopy__(memo) that recurses via copy.deepcopy(child, memo)
    (the common real-world pattern, to share one memo dict across the
    whole recursive copy) raised "takes 1 positional argument(s) but 2
    were given"."""
    env = run("""
import copy
class Node:
    def __init__(val):
        self.val = val
        self.children = []
    def __deepcopy__(memo):
        n = Node(self.val)
        n.children = [copy.deepcopy(c, memo) for c in self.children]
        return n
root = Node(1)
root.children.append(Node(2))
r2 = copy.deepcopy(root)
r2.children[0].val = 99
r = [root.children[0].val, r2.children[0].val]
""", monkeypatch)
    assert env["r"] == [2, 99]
