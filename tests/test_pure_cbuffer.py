"""Tests for cbuffer module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_push_after_pop_reuses_freed_slot(monkeypatch):
    # Regression: push() used to always append to the backing array
    # instead of reusing the slot freed by pop(), so the freshly pushed
    # item became unreachable through get()/list() once the buffer had
    # already been filled once.
    code = (
        "import cbuffer\n"
        "b = cbuffer.create(3)\n"
        "b.push(1)\n"
        "b.push(2)\n"
        "b.push(3)\n"
        "b.pop()\n"
        "b.push(4)\n"
        "lst = b.list()\n"
        "last = b.get(2)\n"
    )
    env = run(code, monkeypatch)
    assert env["lst"] == [1, 2, 4]
    assert env["last"] == 4

def test_push_after_shift_reuses_freed_slot(monkeypatch):
    code = (
        "import cbuffer\n"
        "b = cbuffer.create(3)\n"
        "b.push(1)\n"
        "b.push(2)\n"
        "b.push(3)\n"
        "b.shift()\n"
        "b.push(4)\n"
        "lst = b.list()\n"
    )
    env = run(code, monkeypatch)
    assert env["lst"] == [2, 3, 4]
