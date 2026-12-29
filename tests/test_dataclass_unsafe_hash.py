"""dataclass(unsafe_hash=true) must generate __hash__, per CPython's table:

  eq+frozen            -> generated __hash__
  unsafe_hash=true     -> generated __hash__ (even if frozen=False or eq=False)
  eq only, not frozen  -> __hash__ = None (unhashable)
  eq=false             -> inherited __hash__ left alone

Previously unsafe_hash was swallowed by **ignored_kwargs, so
@dataclass(unsafe_hash=true) stayed unhashable.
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


def test_decorator_unsafe_hash_makes_hashable(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(unsafe_hash=true)
class P:
    x: int
    y: int
r = [hash(P(1, 2)) == hash(P(1, 2)), P(1, 2) == P(1, 2)]
""", monkeypatch)
    assert env["r"] == [True, True]


def test_decorator_unsafe_hash_with_eq_false(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(eq=false, unsafe_hash=true)
class P:
    x: int
r = hash(P(1)) == hash(P(1))
""", monkeypatch)
    assert env["r"] is True


def test_decorator_default_still_unhashable(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass
class P:
    x: int
raised = false
try:
    hash(P(1))
except TypeError:
    raised = true
r = raised
""", monkeypatch)
    assert env["r"] is True


def test_make_dataclass_unsafe_hash(monkeypatch):
    env = run("""
from dataclasses import make_dataclass
P = make_dataclass("P", ["x", "y"], unsafe_hash=true)
r = hash(P(1, 2)) == hash(P(1, 2))
""", monkeypatch)
    assert env["r"] is True


def test_unsafe_hash_in_set_membership(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(unsafe_hash=true)
class P:
    x: int
s = {P(1), P(2), P(1)}
r = [len(s), P(1) in s]
""", monkeypatch)
    assert env["r"] == [2, True]
