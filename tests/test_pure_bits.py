"""Tests for pure EL bits module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_get_bit(monkeypatch):
    env = run("import bits\nr = bits.get(5, 2)", monkeypatch)
    assert env["r"] == 1

def test_get_bit_zero(monkeypatch):
    env = run("import bits\nr = bits.get(5, 1)", monkeypatch)
    assert env["r"] == 0

def test_set_bit(monkeypatch):
    env = run("import bits\nr = bits.set(0, 0)", monkeypatch)
    assert env["r"] == 1

def test_clear_bit(monkeypatch):
    env = run("import bits\nr = bits.clear(3, 0)", monkeypatch)
    assert env["r"] == 2

def test_toggle_bit(monkeypatch):
    env = run("import bits\nr = bits.toggle(4, 2)", monkeypatch)
    assert env["r"] == 0

def test_mask(monkeypatch):
    env = run("import bits\nr = bits.mask(0xFF, 0x0F)", monkeypatch)
    assert env["r"] == 15

def test_popcount(monkeypatch):
    env = run("import bits\nr = bits.popcount(255)", monkeypatch)
    assert env["r"] == 8

def test_popcount_zero(monkeypatch):
    env = run("import bits\nr = bits.popcount(0)", monkeypatch)
    assert env["r"] == 0

def test_has_bit(monkeypatch):
    env = run("import bits\nr1 = bits.has_bit(4, 2)\nr2 = bits.has_bit(4, 1)", monkeypatch)
    assert env["r1"] is True; assert env["r2"] is False

def test_rotate_left(monkeypatch):
    env = run("import bits\nr = bits.rotate_left(1, 1, 8)", monkeypatch)
    assert env["r"] == 2

def test_rotate_right(monkeypatch):
    env = run("import bits\nr = bits.rotate_right(2, 1, 8)", monkeypatch)
    assert env["r"] == 1

def test_set_mask(monkeypatch):
    env = run("import bits\nr = bits.set_mask(0xF0, 0x0F)", monkeypatch)
    assert env["r"] == 255
