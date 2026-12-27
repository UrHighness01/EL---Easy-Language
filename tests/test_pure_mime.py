"""Tests for pure EL mime module (pure_stdlib/mime.el)."""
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


def test_guess_html(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"index.html\")", monkeypatch)
    assert env["v"] == "text/html"


def test_guess_css(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"style.css\")", monkeypatch)
    assert env["v"] == "text/css"


def test_guess_js(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"app.js\")", monkeypatch)
    assert env["v"] == "application/javascript"


def test_guess_png(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"image.png\")", monkeypatch)
    assert env["v"] == "image/png"


def test_guess_unknown(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"file.xyz\")", monkeypatch)
    assert env["v"] == "application/octet-stream"


def test_guess_uppercase_ext(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"FILE.JPG\")", monkeypatch)
    assert env["v"] == "image/jpeg"


def test_guess_mixed_case_ext(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"Archive.TaR\")", monkeypatch)
    assert env["v"] == "application/x-tar"


def test_guess_no_ext(monkeypatch):
    env = run("import mime\nv = mime.guess_type(\"README\")", monkeypatch)
    assert env["v"] == "application/octet-stream"


def test_guess_extension(monkeypatch):
    env = run("import mime\ne = mime.guess_extension(\"text/html\")", monkeypatch)
    assert env["e"] == ".html"


def test_is_text(monkeypatch):
    env = run("import mime\nv = mime.is_text(\"text/plain\")", monkeypatch)
    assert env["v"] is True


def test_is_text_json(monkeypatch):
    env = run("import mime\nv = mime.is_text(\"application/json\")", monkeypatch)
    assert env["v"] is True


def test_is_image(monkeypatch):
    env = run("import mime\nv = mime.is_image(\"image/png\")", monkeypatch)
    assert env["v"] is True


def test_is_image_false(monkeypatch):
    env = run("import mime\nv = mime.is_image(\"text/plain\")", monkeypatch)
    assert env["v"] is False


def test_is_audio(monkeypatch):
    env = run("import mime\nv = mime.is_audio(\"audio/mpeg\")", monkeypatch)
    assert env["v"] is True


def test_is_video(monkeypatch):
    env = run("import mime\nv = mime.is_video(\"video/mp4\")", monkeypatch)
    assert env["v"] is True


def test_types_count(monkeypatch):
    env = run("import mime\nt = mime.types()\nks = keys(t)\nc = len(ks)", monkeypatch)
    assert env["c"] >= 20
