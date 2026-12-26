"""Tests for the pure EL contextvars module (pure_stdlib/contextvars.el).

Regression test: contextvars wasn't implemented at all ("Module
'contextvars' not found").
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_get_set_reset(monkeypatch):
    env = run("""
import contextvars
var = contextvars.ContextVar("myvar", default="default")
v1 = var.get()
tok = var.set("new")
v2 = var.get()
var.reset(tok)
v3 = var.get()
""", monkeypatch)
    assert env["v1"] == "default"
    assert env["v2"] == "new"
    assert env["v3"] == "default"


def test_get_with_no_default_raises_lookup_error(monkeypatch):
    env = run("""
import contextvars
var = contextvars.ContextVar("novar")
caught = null
try:
    var.get()
except LookupError as e:
    caught = str(e)
""", monkeypatch)
    assert env["caught"] == "novar"


def test_get_with_explicit_default_argument(monkeypatch):
    env = run("""
import contextvars
var = contextvars.ContextVar("novar")
v = var.get("fallback")
""", monkeypatch)
    assert env["v"] == "fallback"


def test_copy_context_run(monkeypatch):
    env = run("""
import contextvars

def f():
    return 42

ctx = contextvars.copy_context()
r = ctx.run(f)
""", monkeypatch)
    assert env["r"] == 42
