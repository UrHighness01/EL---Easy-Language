"""Regression test: gettext module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_gettext_noop_passthrough(monkeypatch):
    env = run("""
import gettext
r = gettext.gettext("hello")
""", monkeypatch)
    assert env["r"] == "hello"


def test_ngettext_plural_selection(monkeypatch):
    env = run("""
import gettext
r1 = gettext.ngettext("1 item", "%d items", 1)
r2 = gettext.ngettext("1 item", "%d items", 5)
""", monkeypatch)
    assert env["r1"] == "1 item"
    assert env["r2"] == "%d items"


def test_null_translations_class(monkeypatch):
    env = run("""
import gettext
nt = gettext.NullTranslations()
r = nt.gettext("world")
""", monkeypatch)
    assert env["r"] == "world"
