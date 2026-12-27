"""Regression test: calendar.el lacked JANUARY..DECEMBER integer
constants and IllegalMonthError/IllegalWeekdayError/error."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_month_constants(monkeypatch):
    env = run("""
import calendar
r1 = calendar.JANUARY
r2 = calendar.DECEMBER
r3 = calendar.JUNE
""", monkeypatch)
    assert env["r1"] == 1
    assert env["r2"] == 12
    assert env["r3"] == 6


def test_illegal_month_error_is_value_error(monkeypatch):
    env = run("""
import calendar
caught = false
try:
    raise calendar.IllegalMonthError("bad month number 13; must be 1-12")
except ValueError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
