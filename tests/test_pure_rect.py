"""Tests for rect module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_rect_create(monkeypatch):
    env = run("import rect\nr = rect.rect(0, 0, 50, 50)\nw = r[\"width\"]\nh = r[\"height\"]", monkeypatch)
    assert env["w"] == 50 and env["h"] == 50

def test_rect_area(monkeypatch):
    env = run("import rect\nr = rect.rect(0, 0, 10, 20)\na = rect.area(r)", monkeypatch)
    assert env["a"] == 200

def test_rect_contains(monkeypatch):
    env = run("import rect\nr = rect.rect(10, 10, 100, 100)\nc1 = rect.contains(r, 50, 50)\nc2 = rect.contains(r, 5, 5)", monkeypatch)
    assert env["c1"] is True and env["c2"] is False

def test_rect_intersect(monkeypatch):
    env = run("""import rect
a = rect.rect(0, 0, 10, 10)
b = rect.rect(5, 5, 10, 10)
i = rect.intersect(a, b)
w = i["width"]
""", monkeypatch)
    assert env["w"] == 5

def test_rect_no_intersect(monkeypatch):
    env = run("""import rect
a = rect.rect(0, 0, 5, 5)
b = rect.rect(10, 10, 5, 5)
i = rect.intersect(a, b)
""", monkeypatch)
    assert env["i"] is None

def test_rect_center(monkeypatch):
    env = run("import rect\nr = rect.rect(10, 20, 100, 200)\nc = rect.center(r)\ncx = c[0]\ncy = c[1]", monkeypatch)
    assert env["cx"] == 60 and env["cy"] == 120

def test_rect_translate(monkeypatch):
    env = run("import rect\nr = rect.rect(10, 20, 50, 50)\nr2 = rect.translate(r, 5, 10)\nx = r2[\"x\"]\ny = r2[\"y\"]", monkeypatch)
    assert env["x"] == 15 and env["y"] == 30
