"""Tests for pure EL markdown module (pure_stdlib/markdown.el)."""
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


def test_header_h1(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"# Hello\")", monkeypatch)
    assert "<h1>Hello</h1>" in env["h"]


def test_header_h2(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"## Sub\")", monkeypatch)
    assert "<h2>Sub</h2>" in env["h"]


def test_bold(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"**bold**\")", monkeypatch)
    assert "<strong>bold</strong>" in env["h"]


def test_italic(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"*italic*\")", monkeypatch)
    assert "<em>italic</em>" in env["h"]


def test_unordered_list(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"- a\\n- b\\n- c\")", monkeypatch)
    assert "<ul>" in env["h"]
    assert "<li>a</li>" in env["h"]
    assert "</ul>" in env["h"]


def test_ordered_list(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"1. first\\n2. second\")", monkeypatch)
    assert "<ol>" in env["h"]
    assert "<li>first</li>" in env["h"]


def test_paragraph(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"Hello world\")", monkeypatch)
    assert "<p>Hello world</p>" in env["h"]


def test_link(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"[click](http://ex.com)\")", monkeypatch)
    assert "href" in env["h"]
    assert "click" in env["h"]


def test_image(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"![alt](img.jpg)\")", monkeypatch)
    assert "<img" in env["h"]
    assert "img.jpg" in env["h"]


def test_code_inline(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"text with `code` here\")", monkeypatch)
    assert "<code>" in env["h"]


def test_blockquote(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"> quoted\")", monkeypatch)
    assert "<blockquote>" in env["h"]


def test_hr(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"---\")", monkeypatch)
    assert "<hr />" in env["h"]


def test_multiline(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"# Title\\n\\nPara.\\n\\n- a\\n- b\")", monkeypatch)
    assert "<h1>Title</h1>" in env["h"]
    assert "<p>Para.</p>" in env["h"]


def test_escape_html(monkeypatch):
    env = run("import markdown\nh = markdown.render(\"<script>x</script>\")", monkeypatch)
    assert "&lt;" in env["h"]
