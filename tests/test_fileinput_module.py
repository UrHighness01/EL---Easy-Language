"""Regression test: fileinput module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_input_reads_lines_from_files(monkeypatch, tmp_path):
    f1 = tmp_path / "a.txt"
    f2 = tmp_path / "b.txt"
    f1.write_text("line1\nline2\n")
    f2.write_text("line3\n")

    code = f"""
import fileinput
lines = []
for line in fileinput.input([{str(f1)!r}, {str(f2)!r}]):
    lines.append(line.strip())
fileinput.close()
r = lines
"""
    env = run(code, monkeypatch)
    assert env["r"] == ["line1", "line2", "line3"]


def test_filename_and_lineno_tracking(monkeypatch, tmp_path):
    f1 = tmp_path / "a.txt"
    f1.write_text("x\ny\n")

    code = f"""
import fileinput
seen = []
for line in fileinput.input([{str(f1)!r}]):
    seen.append((fileinput.filename(), fileinput.lineno()))
fileinput.close()
r = seen
"""
    env = run(code, monkeypatch)
    assert env["r"] == [(str(f1), 1), (str(f1), 2)]
