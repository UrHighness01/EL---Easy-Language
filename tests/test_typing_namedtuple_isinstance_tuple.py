"""Regression test: a typing.NamedTuple instance is a real tuple
subclass in Python (isinstance(p, tuple) / issubclass(Point, tuple)
are both True), but EL's pure-EL NamedTuple reimplementation built a
plain ELInstance with no such relationship, so both checks fell
through to an always-False bare Python isinstance/issubclass call.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_namedtuple_instance_isinstance_tuple(monkeypatch):
    env = run("""
from typing import NamedTuple
class Point(NamedTuple):
    x: int
    y: int
p = Point(1, 2)
r_isinstance = isinstance(p, tuple)
r_issubclass = issubclass(Point, tuple)
r_not_int = isinstance(p, int)
r_plain_not_namedtuple = isinstance((1, 2), tuple)
""", monkeypatch)
    assert env["r_isinstance"] is True
    assert env["r_issubclass"] is True
    assert env["r_not_int"] is False
    assert env["r_plain_not_namedtuple"] is True


def test_namedtuple_functional_form_isinstance_tuple(monkeypatch):
    env = run("""
from typing import NamedTuple
Point = NamedTuple("Point", [("x", int), ("y", int)])
p = Point(1, 2)
r_isinstance = isinstance(p, tuple)
""", monkeypatch)
    assert env["r_isinstance"] is True
