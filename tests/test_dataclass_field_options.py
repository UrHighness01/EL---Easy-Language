"""dataclasses option fixes: field(repr=, compare=), @dataclass(kw_only=),
make_dataclass(kw_only=), and CPython-style __init__ argument validation.

Previously field(repr=false/compare=false) were swallowed by **kwargs and
ignored (repr showed the field; eq/lt/hash compared it), @dataclass's
kw_only= was ignored, and __init__ silently defaulted missing required
fields to null instead of raising TypeError.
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


def test_field_compare_false_ignored_in_eq(monkeypatch):
    env = run("""
from dataclasses import dataclass, field
@dataclass
class P:
    x: int
    y: int = field(default=0, compare=false)
r = [P(1, 2) == P(1, 9), P(1, 2) == P(2, 2)]
""", monkeypatch)
    assert env["r"] == [True, False]


def test_field_repr_false_hidden_from_repr(monkeypatch):
    env = run("""
from dataclasses import dataclass, field
@dataclass
class P:
    x: int
    y: int = field(default=0, repr=false)
r = repr(P(1, 2))
""", monkeypatch)
    assert env["r"] == "P(x=1)"


def test_field_compare_false_ignored_in_hash_and_order(monkeypatch):
    env = run("""
from dataclasses import dataclass, field
@dataclass(frozen=true, order=true)
class P:
    x: int
    y: int = field(default=0, compare=false)
r = [hash(P(1, 2)) == hash(P(1, 9)), P(1, 2) < P(1, 9)]
""", monkeypatch)
    assert env["r"] == [True, False]


def test_decorator_kw_only_true(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass(kw_only=true)
class P:
    x: int
matched = false
try:
    P(5)
except TypeError:
    matched = true
r = [P(x=5).x, P.__match_args__, matched]
""", monkeypatch)
    assert env["r"] == [5, (), True]


def test_make_dataclass_kw_only_true(monkeypatch):
    env = run("""
from dataclasses import make_dataclass
P = make_dataclass("P", ["x"], kw_only=true)
matched = false
try:
    P(5)
except TypeError:
    matched = true
r = [P(x=1).x, P.__match_args__, matched]
""", monkeypatch)
    assert env["r"] == [1, (), True]


def test_make_dataclass_field_compare_and_repr_false(monkeypatch):
    env = run("""
from dataclasses import make_dataclass, field
P = make_dataclass("P", ["x", ("y", int, field(default=0, compare=false, repr=false))])
r = [P(1, 2) == P(1, 9), repr(P(1, 2))]
""", monkeypatch)
    assert env["r"] == [True, "P(x=1)"]


def test_init_missing_required_argument_raises(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass
class P:
    x: int
    y: int
try:
    P(1)
except TypeError as e:
    r = str(e)
""", monkeypatch)
    assert "missing 1 required positional argument: 'y'" in env["r"]


def test_init_too_many_unknown_multiple_values(monkeypatch):
    env = run("""
from dataclasses import dataclass
@dataclass
class P:
    x: int
a = "none"
try:
    P(1, 2)
except TypeError:
    a = "too_many"
b = "none"
try:
    P(1, zzz=2)
except TypeError:
    b = "unknown"
c = "none"
try:
    P(1, x=2)
except TypeError:
    c = "multiple"
r = [a, b, c]
""", monkeypatch)
    assert env["r"] == ["too_many", "unknown", "multiple"]
