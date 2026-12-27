"""Regression test: csv.el lacked QUOTE_* constants, Error,
field_size_limit, and writer()/DictWriter() never honored a `quoting`
param at all - csv.writer(f, quoting=csv.QUOTE_ALL) silently ignored it."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_quote_all(monkeypatch):
    env = run("""
import csv
r = csv.writer([["a,b", 1], ["c", 2]], ",", csv.QUOTE_ALL)
""", monkeypatch)
    assert env["r"] == '"a,b","1"\n"c","2"'


def test_quote_nonnumeric(monkeypatch):
    env = run("""
import csv
r = csv.writer([["a", 1], ["c", 2]], ",", csv.QUOTE_NONNUMERIC)
""", monkeypatch)
    assert env["r"] == '"a",1\n"c",2'


def test_quote_minimal_default(monkeypatch):
    env = run("""
import csv
r = csv.writer([["a", 1], ["c,d", 2]])
""", monkeypatch)
    assert env["r"] == 'a,1\n"c,d",2'


def test_quote_none_raises_on_special_char(monkeypatch):
    import pytest
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    with pytest.raises(Exception):
        interp.exec(Parser(Lexer("""
import csv
r = csv.writer([["a,b", 1]], ",", csv.QUOTE_NONE)
""").lex()).parse())


def test_field_size_limit_and_error(monkeypatch):
    env = run("""
import csv
r1 = csv.field_size_limit()
r2 = csv.Error
""", monkeypatch)
    assert env["r1"] == 131072
    assert env["r2"] is not None
