"""Regression test: operator.methodcaller wasn't implemented in the pure
EL stdlib ("Attribute 'methodcaller' not found"), unlike attrgetter/
itemgetter which already existed.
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


def test_methodcaller_basic(monkeypatch):
    env = run("""
import operator
class Greeter:
    def greet(name):
        return "hi " + name
caller = operator.methodcaller("greet", "bob")
result = caller(Greeter())
""", monkeypatch)
    assert env["result"] == "hi bob"


def test_methodcaller_no_args(monkeypatch):
    env = run("""
import operator
class Thing:
    def value():
        return 42
caller = operator.methodcaller("value")
result = caller(Thing())
""", monkeypatch)
    assert env["result"] == 42
