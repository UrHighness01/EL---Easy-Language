"""Regression test: operator.lshift/rshift/ilshift/irshift/matmul/
imatmul/invert/inv/call/is_none/is_not_none were missing from both the
FFI operator wrapper and the pure operator overlay ("Attribute ... not
found")."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


CODE = """
import operator
l = operator.lshift(1, 4)
r = operator.rshift(16, 2)
il = operator.ilshift(1, 2)
ir = operator.irshift(8, 1)
inv1 = operator.invert(5)
inv2 = operator.inv(5)
called = operator.call(lambda a, b: a + b, 1, 2)
none_yes = operator.is_none(null)
none_no = operator.is_not_none(null)
not_none = operator.is_not_none(1)
"""


def _check(env):
    assert env["l"] == 16
    assert env["r"] == 4
    assert env["il"] == 4
    assert env["ir"] == 4
    assert env["inv1"] == -6 and env["inv2"] == -6
    assert env["called"] == 3
    assert env["none_yes"] is True
    assert env["none_no"] is False
    assert env["not_none"] is True


def test_operator_missing_funcs_pure(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    _check(run(CODE, monkeypatch))


def test_operator_missing_funcs_ffi(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    _check(run(CODE, monkeypatch))
