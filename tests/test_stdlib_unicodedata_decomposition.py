"""Regression test: unicodedata wrapper was missing decomposition()."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def test_decomposition_combining_char():
    interp = Interpreter()
    interp.exec(Parser(Lexer("""
import unicodedata
r = unicodedata.decomposition("\\u00e9")
""").lex()).parse())
    assert interp.env.values["r"] == "0065 0301"


def test_decomposition_no_decomposition():
    interp = Interpreter()
    interp.exec(Parser(Lexer("""
import unicodedata
r = unicodedata.decomposition("a")
""").lex()).parse())
    assert interp.env.values["r"] == ""
