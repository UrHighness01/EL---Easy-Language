"""Enum functional API + _missing_, and type(name, bases, ns) class hooks.

- type(name, bases, namespace) now runs the same post-creation hooks as a
  `class` statement: __set_name__ for descriptor instances in the
  namespace, and the nearest ancestor's __init_subclass__ (with the new
  class as implicit cls). Enum's functional API relies on the latter.
- Enum("Color", names_list | "A B" | {"A": 1} | [("A", 1)]) creates a new
  enum class (previously crashed: __new__() takes 1 positional argument).
- EnumClass(value) consults the user's _missing_ hook before raising
  ValueError, like CPython.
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


def test_type_three_arg_runs_init_subclass(monkeypatch):
    env = run("""
events = []
class B:
    def __init_subclass__(): events.append(cls.__name__)
C = type("C", (B,), {})
r = events
""", monkeypatch)
    assert env["r"] == ["C"]


def test_type_three_arg_runs_set_name(monkeypatch):
    env = run("""
events = []
class D:
    def __set_name__(o, n): events.append(n)
C = type("C", (), {"x": D()})
r = events
""", monkeypatch)
    assert env["r"] == ["x"]


def test_type_three_arg_eq_without_hash_unhashable(monkeypatch):
    env = run("""
def _eq(other): return true
C = type("C", (), {"__eq__": _eq})
try:
    hash(C())
    r = "hashable"
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"


def test_enum_functional_list(monkeypatch):
    env = run("""
from enum import Enum
C = Enum("C", ["A", "B"])
r = [C.A.name, C.A.value, C.B.value]
""", monkeypatch)
    assert env["r"] == ["A", 1, 2]


def test_enum_functional_string(monkeypatch):
    env = run("""
from enum import Enum
C = Enum("C", "A B")
r = [C.A.name, C.B.value]
""", monkeypatch)
    assert env["r"] == ["A", 2]


def test_enum_functional_dict_and_pairs(monkeypatch):
    env = run("""
from enum import Enum
C = Enum("C", {"A": 1, "B": 2})
D = Enum("D", [("X", 5), ("Y", 9)])
r = [C.A.value, C.B.value, D.X.value, D.Y.value]
""", monkeypatch)
    assert env["r"] == [1, 2, 5, 9]


def test_enum_functional_iteration_and_lookup(monkeypatch):
    env = run("""
from enum import Enum
C = Enum("C", "A B")
r = [m.name for m in C] + [C(2).name]
""", monkeypatch)
    assert env["r"] == ["A", "B", "B"]


def test_enum_missing_classmethod(monkeypatch):
    env = run("""
from enum import Enum
class C(Enum):
    A = 1
    @classmethod
    def _missing_(v):
        if v == 99: return cls.A
r = C(99).name
""", monkeypatch)
    assert env["r"] == "A"


def test_enum_missing_returning_null_raises_valueerror(monkeypatch):
    env = run("""
from enum import Enum
class C(Enum):
    A = 1
    def _missing_(v): return null
try:
    C(99)
except ValueError:
    r = "ValueError"
""", monkeypatch)
    assert env["r"] == "ValueError"


def test_enum_single_arg_functional_error(monkeypatch):
    env = run("""
from enum import Enum
try:
    Enum("C")
except TypeError:
    r = "TypeError"
""", monkeypatch)
    assert env["r"] == "TypeError"
