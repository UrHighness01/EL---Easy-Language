"""Tests for pure EL html module (pure_stdlib/html.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_doctype(monkeypatch):
    env = run("import html\nd = html.doctype()", monkeypatch)
    assert "DOCTYPE" in env["d"]


def test_h1(monkeypatch):
    env = run("import html\nh = html.h1(\"Hello\")", monkeypatch)
    assert env["h"] == "<h1>Hello</h1>"


def test_p(monkeypatch):
    env = run("import html\np = html.p(\"World\")", monkeypatch)
    assert env["p"] == "<p>World</p>"


def test_a(monkeypatch):
    env = run("import html\na = html.a(\"http://ex.com\", \"click\")", monkeypatch)
    assert "href" in env["a"]


def test_ul(monkeypatch):
    env = run("import html\nu = html.ul([\"a\", \"b\"])", monkeypatch)
    assert "<li>a</li>" in env["u"]


def test_br(monkeypatch):
    env = run("import html\nb = html.br()", monkeypatch)
    assert "<br />" in env["b"]


def test_b(monkeypatch):
    env = run("import html\nb = html.b(\"bold\")", monkeypatch)
    assert env["b"] == "<b>bold</b>"


def test_escape(monkeypatch):
    env = run("import html\nh = html.h1(\"<script>xss</script>\")", monkeypatch)
    assert "&lt;" in env["h"]


def test_table(monkeypatch):
    env = run("import html\nt = html.table([[\"a1\",\"b1\"]], [\"A\",\"B\"])", monkeypatch)
    assert "<table>" in env["t"]


def test_meta(monkeypatch):
    env = run("import html\nm = html.meta(\"utf-8\")", monkeypatch)
    assert "charset" in env["m"]


def test_div(monkeypatch):
    env = run("import html\nd = html.div(\"content\")", monkeypatch)
    assert "<div>" in env["d"]
