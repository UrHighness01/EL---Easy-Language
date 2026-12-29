"""Functional typing.NamedTuple("Point", ...) form.

CPython supports both `class Point(NamedTuple): x: int; y: int` and the
functional form `Point = NamedTuple("Point", "x y")` /
`NamedTuple("Point", [("x", int), ("y", int)], defaults=(0,))`.
EL only supported the class-based form; the functional call returned a
NamedTuple instance and attribute access failed ("Attribute '_fields' not
found on class 'NamedTuple'").
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_functional_namedtuple_pairs(monkeypatch):
    env = run("""
import typing
P = typing.NamedTuple("P", [("x", int), ("y", int)])
p = P(1, 2)
r = [p.x, p.y, str(p)]
""", monkeypatch)
    assert env["r"] == [1, 2, "P(x=1, y=2)"]


def test_functional_namedtuple_string_fields(monkeypatch):
    env = run("""
import typing
P = typing.NamedTuple("P", "x y")
Q = typing.NamedTuple("Q", "a, b")
r = [P(1, 2).y, Q(3, 4).b]
""", monkeypatch)
    assert env["r"] == [2, 4]


def test_functional_namedtuple_defaults(monkeypatch):
    env = run("""
import typing
P = typing.NamedTuple("P", "x y", defaults=(0,))
r = [P(1).x, P(1).y, P(1, 9).y]
""", monkeypatch)
    assert env["r"] == [1, 0, 9]


def test_functional_namedtuple_unpack_and_len(monkeypatch):
    env = run("""
import typing
P = typing.NamedTuple("P", "x y")
a, b = P(3, 4)
r = [a, b, len(P(1, 2))]
""", monkeypatch)
    assert env["r"] == [3, 4, 2]


def test_class_based_namedtuple_still_works(monkeypatch):
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
p = Point(1, 2)
r = [p.x, p.y, str(p)]
""", monkeypatch)
    assert env["r"] == [1, 2, "Point(x=1, y=2)"]
