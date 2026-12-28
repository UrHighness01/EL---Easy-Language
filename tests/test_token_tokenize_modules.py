"""Regression test: token and tokenize modules had no implementation
at all - neither pure EL nor FFI."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_token_constants(monkeypatch):
    env = run("""
import token
r1 = token.NAME
r2 = token.tok_name[token.NAME]
""", monkeypatch)
    assert env["r1"] == 1
    assert env["r2"] == "NAME"


def test_tokenize_with_el_readline(monkeypatch):
    env = run("""
import tokenize
import io

src = "x = 1\\n"
f = io.BytesIO(src.encode("utf-8"))
toks = tokenize.tokenize(f.readline)
r = [t.string for t in toks]
""", monkeypatch)
    assert "x" in env["r"]
    assert "=" in env["r"]
    assert "1" in env["r"]


def test_tokenize_with_python_method_readline(monkeypatch):
    """sys.stdin.readline is a PythonMethod (has `py_method`, not
    `py_func`); the FFI tokenize adapter used to look up `.py_func`."""
    import io
    import sys as _sys
    monkeypatch.setattr(_sys, "stdin", io.StringIO("x = 1\n"))
    env = run("""
import tokenize
import sys
toks = tokenize.generate_tokens(sys.stdin.readline)
r = [t.string for t in toks]
""", monkeypatch)
    assert "x" in env["r"]
    assert "=" in env["r"]
    assert "1" in env["r"]
