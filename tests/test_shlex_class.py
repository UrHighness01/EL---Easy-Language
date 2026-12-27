"""Regression test: shlex module (both pure and FFI) only exposed the
three free functions split/quote/join, not the shlex.shlex class -
Python's primary API for incremental/custom tokenization."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_get_token_pure(monkeypatch):
    env = run("""
import shlex
lex = shlex.shlex("foo bar baz", null, true)
r = []
while true:
    tok = lex.get_token()
    if tok is lex.eof:
        break
    r.append(tok)
""", monkeypatch, True)
    assert env["r"] == ["foo", "bar", "baz"]


def test_get_token_ffi(monkeypatch):
    env = run("""
import shlex
lex = shlex.shlex("foo bar baz", null, true)
r = []
while true:
    tok = lex.get_token()
    if tok is null:
        break
    r.append(tok)
""", monkeypatch, False)
    assert env["r"] == ["foo", "bar", "baz"]


def test_iteration_pure(monkeypatch):
    env = run("""
import shlex
lex = shlex.shlex("a b c", null, true)
r = [t for t in lex]
""", monkeypatch, True)
    assert env["r"] == ["a", "b", "c"]


def test_push_token_pure(monkeypatch):
    env = run("""
import shlex
lex = shlex.shlex("x y", null, true)
t1 = lex.get_token()
lex.push_token(t1)
r = lex.get_token()
""", monkeypatch, True)
    assert env["r"] == "x"
