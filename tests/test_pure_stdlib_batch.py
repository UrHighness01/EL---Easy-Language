"""Tests for cbuffer module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_cbuffer_create(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(5)\ns = b.size()\nc = b.capacity()", monkeypatch)
    assert env["s"] == 0 and env["c"] == 5

def test_cbuffer_push_get(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(10)\nb.push(20)\nv1 = b.get(0)\nv2 = b.get(1)", monkeypatch)
    assert env["v1"] == 10 and env["v2"] == 20

def test_cbuffer_overwrite(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(2)\nb.push(1)\nb.push(2)\nb.push(3)\ns = b.size()\nv1 = b.get(0)\nv2 = b.get(1)", monkeypatch)
    assert env["s"] == 2 and env["v1"] == 2 and env["v2"] == 3

def test_cbuffer_pop(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(1)\nb.push(2)\nv = b.pop()\ns = b.size()", monkeypatch)
    assert env["v"] == 2 and env["s"] == 1

def test_cbuffer_shift(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(1)\nb.push(2)\nv = b.shift()\ns = b.size()", monkeypatch)
    assert env["v"] == 1 and env["s"] == 1

def test_cbuffer_first_last(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(1)\nb.push(2)\nf = b.first()\nl = b.last()", monkeypatch)
    assert env["f"] == 1 and env["l"] == 2

def test_cbuffer_full_empty(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(2)\ne1 = b.empty()\nb.push(1)\nb.push(2)\nf = b.full()\ne2 = b.empty()", monkeypatch)
    assert env["e1"] is True and env["f"] is True and env["e2"] is False

def test_cbuffer_list(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(1)\nb.push(2)\nb.push(3)\nl = b.list()\nc = len(l)", monkeypatch)
    assert env["c"] == 3

def test_cbuffer_clear(monkeypatch):
    env = run("import cbuffer\nb = cbuffer.create(3)\nb.push(1)\nb.clear()\ns = b.size()", monkeypatch)
    assert env["s"] == 0
