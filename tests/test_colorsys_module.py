"""Regression test: colorsys module had no implementation at all,
neither pure EL nor FFI."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


SRC = """
import colorsys
h, l, s = colorsys.rgb_to_hls(0.5, 0.25, 0.75)
r, g, b = colorsys.hls_to_rgb(h, l, s)
h2, s2, v2 = colorsys.rgb_to_hsv(0.2, 0.6, 0.9)
r2, g2, b2 = colorsys.hsv_to_rgb(h2, s2, v2)
y, i, q = colorsys.rgb_to_yiq(0.3, 0.4, 0.5)
r3, g3, b3 = colorsys.yiq_to_rgb(y, i, q)
"""


def test_hls_roundtrip_pure(monkeypatch):
    env = run(SRC, monkeypatch, True)
    assert abs(env["r"] - 0.5) < 1e-9
    assert abs(env["g"] - 0.25) < 1e-9
    assert abs(env["b"] - 0.75) < 1e-9


def test_hsv_roundtrip_pure(monkeypatch):
    env = run(SRC, monkeypatch, True)
    assert abs(env["r2"] - 0.2) < 1e-9
    assert abs(env["g2"] - 0.6) < 1e-9
    assert abs(env["b2"] - 0.9) < 1e-9


def test_yiq_roundtrip_ffi(monkeypatch):
    env = run(SRC, monkeypatch, False)
    assert abs(env["r3"] - 0.3) < 1e-9
    assert abs(env["g3"] - 0.4) < 1e-9
    assert abs(env["b3"] - 0.5) < 1e-9


def test_constants(monkeypatch):
    env = run("""
import colorsys
r1 = colorsys.ONE_THIRD
r2 = colorsys.ONE_SIXTH
r3 = colorsys.TWO_THIRD
""", monkeypatch, False)
    assert abs(env["r1"] - 1.0 / 3.0) < 1e-12
    assert abs(env["r2"] - 1.0 / 6.0) < 1e-12
    assert abs(env["r3"] - 2.0 / 3.0) < 1e-12
