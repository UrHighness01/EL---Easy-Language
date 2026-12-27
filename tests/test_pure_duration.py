"""Tests for duration module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_format_seconds(monkeypatch):
    env = run("import duration\nr = duration.format(30)", monkeypatch)
    assert "30" in env["r"]

def test_format_minutes(monkeypatch):
    env = run("import duration\nr = duration.format(90)", monkeypatch)
    assert "m" in env["r"]

def test_format_hours(monkeypatch):
    env = run("import duration\nr = duration.format(3661)", monkeypatch)
    assert "h" in env["r"]

def test_ago_just_now(monkeypatch):
    env = run("import duration\nr = duration.ago(3)", monkeypatch)
    assert "just now" in env["r"]

def test_ago_seconds(monkeypatch):
    env = run("import duration\nr = duration.ago(30)", monkeypatch)
    assert "seconds" in env["r"]

def test_ago_minutes(monkeypatch):
    env = run("import duration\nr = duration.ago(120)", monkeypatch)
    assert "minutes" in env["r"]

def test_parse(monkeypatch):
    env = run("import duration\nr = duration.parse(\"1h 30m\")", monkeypatch)
    assert env["r"] == 5400

def test_short(monkeypatch):
    env = run("import duration\nr = duration.short(7200)", monkeypatch)
    assert env["r"] == "2h"

def test_parse_negative(monkeypatch):
    env = run("import duration\nr = duration.parse(\"-1h 30m\")", monkeypatch)
    assert env["r"] == -5400

def test_parse_between_roundtrip(monkeypatch):
    env = run(
        "import duration\n"
        "formatted = duration.between(100, 50)\n"
        "r = duration.parse(formatted)",
        monkeypatch,
    )
    assert env["r"] == -50
