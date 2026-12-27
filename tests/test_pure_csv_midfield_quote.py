"""Regression test: csv.el's reader()/parse_line() treated a literal
`"` character anywhere in an unquoted field as the start/end of a quoted
section, instead of only at the start of a field (CPython's csv module
only gives the quote char special meaning as the very first character
of a field; elsewhere it's a literal character). This silently dropped
quote characters from fields like `ab"cd",ef` -> real csv keeps them:
['ab"cd"', 'ef'], but the old EL code produced ['abcd', 'ef']."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_quote_mid_field_is_literal(monkeypatch):
    env = run("""
import csv
r = csv.reader("ab\\"cd\\",ef\\n")
""", monkeypatch)
    assert env["r"] == [['ab"cd"', 'ef']]


def test_quote_after_closing_quote_is_literal(monkeypatch):
    env = run("""
import csv
r = csv.reader("\\"ab\\"cd\\"ef,x\\n")
""", monkeypatch)
    assert env["r"] == [['abcd"ef', 'x']]


def test_properly_quoted_field_still_works(monkeypatch):
    env = run("""
import csv
r = csv.reader("\\"normal, quoted\\",x\\n")
""", monkeypatch)
    assert env["r"] == [['normal, quoted', 'x']]


def test_csv_utils_parse_line_mid_field_quote_literal(monkeypatch):
    env = run("""
import csv_utils
r = csv_utils.parse_line("ab\\"cd\\",ef")
""", monkeypatch)
    assert env["r"] == ['ab"cd"', 'ef']
