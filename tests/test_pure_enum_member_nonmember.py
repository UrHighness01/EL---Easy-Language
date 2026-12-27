"""Regression test: enum.el lacked member()/nonmember() (Python 3.11),
and fixing it surfaced a real local-variable-shadowing bug: naming the
new-member loop local `member` (same as the new wrapper class) made
isinstance(val, member) inside _build_enum_members see the loop local
instead of the class, since EL hoists an assigned name as local to the
whole function."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_nonmember_stays_plain_attribute(monkeypatch):
    env = run("""
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2
    BLUE = enum.nonmember(99)

r = Color.BLUE
members = list(Color)
""", monkeypatch)
    assert env["r"] == 99
    assert [m.name for m in env["members"]] == ["RED", "GREEN"]


def test_member_forces_callable_to_become_member(monkeypatch):
    env = run("""
import enum

class Color(enum.Enum):
    RED = 1
    describe = enum.member(lambda: "a color")

members = list(Color)
r = members[1].name
""", monkeypatch)
    assert env["r"] == "describe"


def test_ordinary_enum_still_works(monkeypatch):
    env = run("""
import enum

class Color(enum.Enum):
    RED = 1
    GREEN = 2

r = Color.RED.value
""", monkeypatch)
    assert env["r"] == 1
