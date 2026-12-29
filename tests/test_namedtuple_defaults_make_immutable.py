"""namedtuple: defaults=, _make(), validation, immutability, __match_args__.

The pure-EL collections.namedtuple previously:
- rejected the `defaults=` keyword (TypeError: Unexpected keyword args)
- had no _make classmethod
- silently ignored extra positional args and unknown keyword args
- allowed field reassignment (p.x = 5) instead of AttributeError
- had no __match_args__ for positional class-pattern matching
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


def test_namedtuple_defaults_kwarg(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y", defaults=(0,))
r = [P(1).x, P(1).y, P(1, 2).y]
""", monkeypatch)
    assert env["r"] == [1, 0, 2]


def test_namedtuple_defaults_too_many_raises(monkeypatch):
    env = run("""
from collections import namedtuple
try:
    namedtuple("P", "x", defaults=(1, 2))
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"


def test_namedtuple_make_classmethod(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y")
r = P._make([5, 6]).y
""", monkeypatch)
    assert env["r"] == 6


def test_namedtuple_make_wrong_length_raises(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y")
try:
    P._make([1])
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"


def test_namedtuple_argument_validation(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y")
a = "none"
try:
    P(1, 2, 3)
except TypeError:
    a = "extra"
b = "none"
try:
    P(1, 2, z=3)
except TypeError:
    b = "unknown_kw"
c = "none"
try:
    P(1, 2, x=5)
except TypeError:
    c = "multiple"
r = [a, b, c]
""", monkeypatch)
    assert env["r"] == ["extra", "unknown_kw", "multiple"]


def test_namedtuple_fields_are_immutable(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y")
p = P(1, 2)
try:
    p.x = 5
    r = "noerr"
except AttributeError:
    r = "AttributeError"
""", monkeypatch)
    assert env["r"] == "AttributeError"


def test_namedtuple_match_args(monkeypatch):
    env = run("""
from collections import namedtuple
P = namedtuple("P", "x y")
r = P.__match_args__
""", monkeypatch)
    assert env["r"] == ("x", "y")
