"""Regression test: linecache module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_getline_and_getlines(tmp_path):
    f = tmp_path / "sample.txt"
    f.write_text("line1\nline2\nline3\n")
    env = run(f"""
import linecache
line = linecache.getline({str(f)!r}, 2)
lines = linecache.getlines({str(f)!r})
linecache.clearcache()
""")
    assert env["line"] == "line2\n"
    assert len(env["lines"]) == 3


def test_checkcache_no_args():
    env = run("""
import linecache
linecache.checkcache()
r = true
""")
    assert env["r"] is True
