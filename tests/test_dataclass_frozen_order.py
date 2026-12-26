"""Regression test: @dataclass(frozen=true) / @dataclass(order=true)
crashed with "Unexpected keyword args: frozen" - the pure EL
dataclasses.dataclass() decorator only ever accepted the bare
`@dataclass` form (a single positional class argument), never the
parenthesized keyword-argument form Python's real dataclasses module
supports.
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


def test_plain_dataclass_still_works(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass
class Point:
    x: int
    y: int
p1 = Point(1, 2)
p2 = Point(1, 2)
eq = (p1 == p2)
""", monkeypatch)
    assert env["eq"] is True


def test_frozen_blocks_reassignment(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(frozen=true)
class Point:
    x: int
    y: int
p = Point(1, 2)
caught = false
try:
    p.x = 5
except Exception as e:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
    assert env["p"].x == 1


def test_order_enables_comparison(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(order=true)
class Ordered:
    v: int
a = Ordered(1)
b = Ordered(2)
lt = a < b
gt = a > b
""", monkeypatch)
    assert env["lt"] is True
    assert env["gt"] is False


def test_frozen_and_order_together(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(frozen=true, order=true)
class P:
    v: int
a = P(1)
b = P(2)
lt = a < b
caught = false
try:
    a.v = 99
except Exception as e:
    caught = true
""", monkeypatch)
    assert env["lt"] is True
    assert env["caught"] is True


def test_frozen_dataclass_is_hashable_by_field_values(monkeypatch):
    """Frozen dataclasses previously had no __hash__ at all, so equal
    instances (same field values) hashed differently (identity-based
    default), unlike real Python where frozen+eq generates a __hash__
    from the field tuple.
    """
    env = run("""
from dataclasses import dataclass
@dataclass(frozen=true)
class P:
    x: int
    y: int
a = P(1, 2)
b = P(1, 2)
c = P(1, 3)
same_hash = hash(a) == hash(b)
different_hash = hash(a) != hash(c)
s = {a, b, c}
""", monkeypatch)
    assert env["same_hash"] is True
    assert env["different_hash"] is True
    assert len(env["s"]) == 2


def test_eq_false_disables_generated_equality_and_hash(monkeypatch):
    """@dataclass(eq=false) previously had no effect at all (eq was
    silently swallowed into **ignored_kwargs), so equal-valued
    instances still compared equal instead of falling back to
    identity-based equality, unlike real Python.
    """
    env = run("""
from dataclasses import dataclass
@dataclass(eq=false)
class P:
    v: int
a = P(1)
b = P(1)
eq_diff = (a == b)
eq_same = (a == a)

@dataclass(frozen=true, eq=false)
class Q:
    v: int
x = Q(1)
y = Q(1)
hash_eq = hash(x) == hash(y)
q_eq = (x == y)
""", monkeypatch)
    assert env["eq_diff"] is False
    assert env["eq_same"] is True
    assert env["hash_eq"] is False
    assert env["q_eq"] is False


def test_dataclass_inheritance_keeps_parent_fields_and_factories(monkeypatch):
    """A dataclass subclassing another dataclass previously only used
    its own __annotations__ for _fields, silently dropping every
    inherited field - and losing the parent's field(default_factory=...)
    callables entirely, since the base class's field() marker attribute
    is deleted off the base class once consumed during its own
    decoration, leaving nothing for a subclass to rediscover.
    """
    env = run("""
from dataclasses import dataclass, field

@dataclass
class Point:
    x: int
    y: int = 0
    tags: list = field(default_factory=list)

@dataclass
class Point3D(Point):
    z: int = 0

p1 = Point3D(1, 2, z=3)
p2 = Point3D(4, 5, z=6)
p1.tags.append("a")
r = [p1.x, p1.y, p1.z, p1.tags, p2.tags, p2.tags is p1.tags]
""", monkeypatch)
    assert env["r"] == [1, 2, 3, ["a"], [], False]


def test_frozen_instance_error_symbol_exists(monkeypatch):
    """`from dataclasses import FrozenInstanceError` failed with "Symbol
    'FrozenInstanceError' not found in module 'dataclasses'" - the pure
    EL dataclasses overlay never defined it, even though it's part of
    Python's dataclasses API (an AttributeError subclass). EL classes
    can't subclass native exception types, so it's exposed bound to
    AttributeError; catching it still catches the frozen-assignment
    error from the same module."""
    env = run("""
from dataclasses import dataclass, FrozenInstanceError
@dataclass(frozen=true)
class Point:
    x: int
    y: int
p = Point(1, 2)
caught = false
try:
    p.x = 5
except FrozenInstanceError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
    assert env["p"].x == 1
