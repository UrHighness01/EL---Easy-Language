"""Tests for the pure EL enum module (enum.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_enum_member_name_and_value(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_value = Color.RED.value
r_name = Color.RED.name
""", monkeypatch)
    assert env["r_value"] == 1
    assert env["r_name"] == "RED"


def test_enum_member_repr(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
r = str(Color.RED)
""", monkeypatch)
    assert env["r"] == "Color.RED"


def test_enum_member_equality(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_eq = (Color.RED == Color.RED)
r_neq = (Color.RED == Color.GREEN)
""", monkeypatch)
    assert env["r_eq"] is True
    assert env["r_neq"] is False


def test_enum_iteration(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3
names = []
for c in Color:
    names.append(c.name)
""", monkeypatch)
    assert env["names"] == ["RED", "GREEN", "BLUE"]


def test_enum_value_lookup_constructor(monkeypatch):
    env = run("""
from enum import Enum
class Status(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
r = Status("active")
r_name = r.name
""", monkeypatch)
    assert env["r_name"] == "ACTIVE"


def test_enum_value_lookup_invalid_raises_value_error(monkeypatch):
    code = """
from enum import Enum
class Status(Enum):
    ACTIVE = "active"
caught = false
try:
    Status("nope")
except ValueError:
    caught = true
"""
    env = run(code, monkeypatch)
    assert env["caught"] is True


def test_enum_members_are_identity_distinct(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_is = (Color.RED is Color.RED)
r_isnot = (Color.RED is Color.GREEN)
""", monkeypatch)
    assert env["r_is"] is True
    assert env["r_isnot"] is False
