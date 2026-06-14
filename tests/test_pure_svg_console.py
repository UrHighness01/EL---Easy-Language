"""Tests for svg and console modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_svg_svg_basic(monkeypatch):
    env = run("import svg\nr = svg.svg(100, 50)", monkeypatch)
    assert "<svg" in env["r"] and "100" in env["r"]

def test_svg_circle(monkeypatch):
    env = run("import svg\nr = svg.circle(50, 50, 30)", monkeypatch)
    assert "<circle" in env["r"]

def test_svg_line(monkeypatch):
    env = run("import svg\nr = svg.line(0, 0, 100, 100)", monkeypatch)
    assert "<line" in env["r"]

def test_svg_ellipse(monkeypatch):
    env = run("import svg\nr = svg.ellipse(50, 50, 40, 20)", monkeypatch)
    assert "<ellipse" in env["r"]

def test_svg_text(monkeypatch):
    env = run("import svg\nr = svg.text(10, 20, \"Hello\")", monkeypatch)
    assert "<text" in env["r"] and "Hello" in env["r"]

def test_console_title(monkeypatch):
    env = run("import console\nr = console.columns([\"a\", \"b\", \"c\"], 2)", monkeypatch)
    assert "a" in env["r"]

def test_console_rule(monkeypatch):
    env = run("import console\nconsole.rule(\"-\", 10)", monkeypatch)
    assert True  # smoke test - no crash
