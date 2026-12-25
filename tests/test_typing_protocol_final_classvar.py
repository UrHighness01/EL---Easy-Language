"""Regression test: typing.Protocol/Final/ClassVar/Annotated weren't
exported at all ("Symbol 'Protocol' not found in module 'typing'"),
even though these are common annotations (a structural-typing base
class, a constant marker, a class-variable marker, and a metadata
wrapper) that real-world EL code imports alongside List/Optional/etc.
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


def test_protocol_importable_and_subclassable(monkeypatch):
    env = run("""
from typing import Protocol

class Comparable(Protocol):
    def compare():
        pass

class Impl(Comparable):
    def compare():
        return 1

r = Impl().compare()
""", monkeypatch)
    assert env["r"] == 1


def test_final_and_classvar_importable_and_subscriptable(monkeypatch):
    env = run("""
from typing import Final, ClassVar, Annotated

CONST: Final = 10
ANNOTATED_TYPE = Annotated[int, "metadata"]

class Foo:
    count: ClassVar[int] = 0

r = [CONST, Foo.count]
""", monkeypatch)
    assert env["r"] == [10, 0]
