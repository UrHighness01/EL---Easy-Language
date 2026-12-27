"""Regression test: html.parser submodule had no implementation at all
(html.py only exists as a pure-EL templating module, unrelated to
Python's real html.parser.HTMLParser streaming parser)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_htmlparser_feed(monkeypatch):
    env = run("""
import html.parser
p = html.parser.HTMLParser()
p.feed("<p>hello</p>")
r = true
""", monkeypatch)
    assert env["r"] is True


def test_htmlparser_unescape(monkeypatch):
    env = run("""
import html.parser
r = html.parser.unescape("&amp;")
""", monkeypatch)
    assert env["r"] == "&"
