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

def test_format_unit_index_not_off_by_one(monkeypatch):
    # Regression: format() used to report the unit one size class too large
    # (e.g. 2048 bytes -> "2.0 MiB" instead of "2.0 KiB") because the loop
    # checked val < divisor *before* dividing, misaligning the unit index.
    env = run("import bytesize\nr = bytesize.format(2048, false)", monkeypatch)
    assert env["r"] == "2.0 KiB"
    env = run("import bytesize\nr = bytesize.format(1048576, false)", monkeypatch)
    assert env["r"] == "1.0 MiB"
    env = run("import bytesize\nr = bytesize.format(1500, true)", monkeypatch)
    assert env["r"] == "1.5 KB"

def test_format_decimal_boundary_uses_1000_not_1024(monkeypatch):
    # Regression: the small-value early-return threshold was hardcoded to
    # 1024 regardless of the decimal flag, so format(1000, true) returned
    # "1000 B" instead of "1.0 KB".
    env = run("import bytesize\nr = bytesize.format(1000, true)", monkeypatch)
    assert env["r"] == "1.0 KB"
    env = run("import bytesize\nr = bytesize.format(999, true)", monkeypatch)
    assert env["r"] == "999 B"
