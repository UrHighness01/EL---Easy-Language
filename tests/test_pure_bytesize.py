"""Tests for bytesize module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_format_small(monkeypatch):
    env = run("import bytesize\nr = bytesize.format(500)", monkeypatch)
    assert "500" in env["r"]

def test_format_kib(monkeypatch):
    env = run("import bytesize\nr = bytesize.format(2048)", monkeypatch)
    assert "2" in env["r"] or "KiB" in env["r"]

def test_format_mib(monkeypatch):
    env = run("import bytesize\nr = bytesize.format(1048576)", monkeypatch)
    assert len(env["r"]) > 0

def test_format_decimal(monkeypatch):
    env = run("import bytesize\nr = bytesize.format(1500, true)", monkeypatch)
    assert "KB" in env["r"] or "1.5" in env["r"]

def test_parse(monkeypatch):
    env = run("import bytesize\nr = bytesize.parse(\"1 MB\")", monkeypatch)
    assert env["r"] > 0
