"""Tests for pager module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_page_info_first(monkeypatch):
    env = run("""import pager
r = pager.page_info(100, 1, 10)
p = r["page"]
tp = r["total_pages"]
hp = r["has_prev"]
hn = r["has_next"]
""", monkeypatch)
    assert env["p"] == 1 and env["tp"] == 10 and env["hp"] is False and env["hn"] is True

def test_page_info_mid(monkeypatch):
    env = run("""import pager
r = pager.page_info(50, 3, 10)
p = r["page"]
s = r["start"]
e = r["end"]
""", monkeypatch)
    assert env["p"] == 3 and env["s"] == 20 and env["e"] == 30

def test_page_info_out_of_range(monkeypatch):
    env = run("""import pager
r = pager.page_info(20, 999, 10)
p = r["page"]
""", monkeypatch)
    assert env["p"] == 2  # clamped to last page

def test_page_info_empty_total(monkeypatch):
    env = run("""import pager
r = pager.page_info(0, 1, 20)
p = r["page"]
tp = r["total_pages"]
s = r["start"]
e = r["end"]
""", monkeypatch)
    assert env["p"] == 1 and env["tp"] == 1 and env["s"] == 0 and env["e"] == 0

def test_pages_empty_total(monkeypatch):
    env = run("""import pager
r = pager.pages(0, 20)
n = len(r)
""", monkeypatch)
    assert env["n"] == 1

def test_offset(monkeypatch):
    env = run("import pager\nr = pager.offset(3, 20)", monkeypatch)
    assert env["r"] == 40

def test_prev_page(monkeypatch):
    env = run("import pager\nr = pager.prev_page(5)", monkeypatch)
    assert env["r"] == 4

def test_next_page(monkeypatch):
    env = run("import pager\nr = pager.next_page(3, 10)", monkeypatch)
    assert env["r"] == 4
