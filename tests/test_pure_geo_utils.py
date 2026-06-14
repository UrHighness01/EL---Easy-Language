"""Tests for geo_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_country_name_us(monkeypatch):
    env = run("import geo_utils\nr = geo_utils.country_name(\"US\")", monkeypatch)
    assert "States" in env["r"]

def test_country_name_null(monkeypatch):
    env = run("import geo_utils\nr = geo_utils.country_name(\"ZZ\")", monkeypatch)
    assert env["r"] is None

def test_country_code(monkeypatch):
    env = run("import geo_utils\nr = geo_utils.country_code(\"Canada\")", monkeypatch)
    assert env["r"] == "CA"
