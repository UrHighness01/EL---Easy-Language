"""Regression test: filecmp module had no implementation at all."""
from __future__ import annotations
import tempfile
import os
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_cmp_identical_files(monkeypatch, tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("same content")
    f2.write_text("same content")
    env = run(f"""
import filecmp
r = filecmp.cmp({str(f1)!r}, {str(f2)!r})
""", monkeypatch)
    assert env["r"] is True


def test_cmp_different_files(monkeypatch, tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("content one")
    f2.write_text("content two")
    env = run(f"""
import filecmp
r = filecmp.cmp({str(f1)!r}, {str(f2)!r}, false)
""", monkeypatch)
    assert env["r"] is False


def test_bufsize_constant(monkeypatch):
    env = run("""
import filecmp
r = filecmp.BUFSIZE
""", monkeypatch)
    assert env["r"] > 0
