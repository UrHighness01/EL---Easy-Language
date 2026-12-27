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


def test_header_escapes_raw_html(monkeypatch):
    # Only the <p> paragraph path pre-escaped text before _parse_inline();
    # headers, blockquotes and list items didn't, so raw HTML/script tags
    # in those constructs passed straight through unescaped - an XSS risk.
    env = run('import markdown\nh = markdown.render("# <script>alert(1)</script>")', monkeypatch)
    assert "<script>" not in env["h"]
    assert "&lt;script&gt;" in env["h"]


def test_blockquote_escapes_raw_html(monkeypatch):
    env = run('import markdown\nh = markdown.render("> <script>alert(1)</script>")', monkeypatch)
    assert "<script>" not in env["h"]


def test_list_item_escapes_raw_html(monkeypatch):
    env = run('import markdown\nh = markdown.render("- <script>alert(1)</script>")', monkeypatch)
    assert "<script>" not in env["h"]


def test_ordered_list_item_escapes_raw_html(monkeypatch):
    env = run('import markdown\nh = markdown.render("1. <script>alert(1)</script>")', monkeypatch)
    assert "<script>" not in env["h"]


def test_header_still_supports_inline_formatting_after_escaping(monkeypatch):
    env = run('import markdown\nh = markdown.render("# **Bold** header")', monkeypatch)
    assert "<strong>Bold</strong>" in env["h"]


def test_inline_code_not_double_escaped(monkeypatch):
    # render() pre-escapes the whole line before calling _parse_inline(),
    # which previously escaped inline code spans again, turning "<" into
    # "&amp;lt;" and "&" into "&amp;amp;" instead of "&lt;" and "&amp;".
    env = run('import markdown\nh = markdown.render("code `a<b` end")', monkeypatch)
    assert "<code>a&lt;b</code>" in env["h"]
    assert "&amp;lt;" not in env["h"]


def test_inline_code_ampersand_not_double_escaped(monkeypatch):
    env = run('import markdown\nh = markdown.render("text `x&y` more")', monkeypatch)
    assert "<code>x&amp;y</code>" in env["h"]
    assert "&amp;amp;" not in env["h"]


def test_header_inline_code_not_double_escaped(monkeypatch):
    env = run('import markdown\nh = markdown.render("# code `a<b` end")', monkeypatch)
    assert "<h1>code <code>a&lt;b</code> end</h1>" in env["h"]
