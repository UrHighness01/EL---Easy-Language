"""Regression test: the class-based `class Point(NamedTuple): x: int;
y: int` form wasn't implemented at all ("Symbol 'NamedTuple' not found
in module 'typing'").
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


def test_namedtuple_field_access_and_repr(monkeypatch):
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
p = Point(1, 2)
r_x = p.x
r_y = p.y
r_repr = str(p)
""", monkeypatch)
    assert env["r_x"] == 1
    assert env["r_y"] == 2
    assert env["r_repr"] == "Point(x=1, y=2)"


def test_namedtuple_unpacking_and_indexing(monkeypatch):
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
p = Point(1, 2)
a, b = p
r0 = p[0]
r1 = p[1]
r_len = len(p)
""", monkeypatch)
    assert env["a"] == 1
    assert env["b"] == 2
    assert env["r0"] == 1
    assert env["r1"] == 2
    assert env["r_len"] == 2


def test_namedtuple_equality(monkeypatch):
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
r = (Point(1, 2) == Point(1, 2))
r2 = (Point(1, 2) == Point(1, 3))
""", monkeypatch)
    assert env["r"] is True
    assert env["r2"] is False


def test_namedtuple_equality_against_plain_tuple(monkeypatch):
    # Regression test: a NamedTuple is a real tuple subclass in real
    # Python, so it compares equal to a plain tuple with the same
    # values too - __eq__ only ever compared against another instance
    # of the exact same NamedTuple class, returning NotImplemented
    # (so EL's dunder dispatch fell back to identity, i.e. False) for
    # `Point(1, 2) == (1, 2)`.
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
r = (Point(1, 2) == (1, 2))
r2 = (Point(1, 2) == (1, 3))
""", monkeypatch)
    assert env["r"] is True
    assert env["r2"] is False


def test_namedtuple_type_does_not_crash(monkeypatch):
    # Regression test: `type(p)` (which returns the ELClass Point itself,
    # matching real Python's `type(p) is Point`) crashed with "Undefined
    # variable 'self'" whenever printed/str()'d. _try_class_dunder(), used
    # to support metaclass-level dunders like Enum's `__repr__` on the
    # class object, incorrectly grabbed *any* __repr__ found while walking
    # the MRO - including an ordinary instance method such as NamedTuple's
    # own `__repr__` (which references `self`) - and called it bound only
    # to `cls` with no `self` in scope at all.
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
p = Point(1, 2)
t = type(p)
r_str = str(t)
r_name = t.__name__
""", monkeypatch)
    assert env["r_str"] == "<class 'Point'>"
    assert env["r_name"] == "Point"


def test_namedtuple_replace(monkeypatch):
    # Regression test: _replace() was missing entirely
    # ("Attribute '_replace' not found") - only _asdict/_astuple
    # existed.
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int = 0
p = Point(3, 4)
p2 = p._replace(x=10)
r_x = p2.x
r_y = p2.y
orig_x = p.x
""", monkeypatch)
    assert env["r_x"] == 10
    assert env["r_y"] == 4
    assert env["orig_x"] == 3
