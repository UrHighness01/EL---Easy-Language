"""Regression test: mimetypes module had no implementation at all,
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


def test_guess_type_html_pure(monkeypatch):
    env = run("""
import mimetypes
r = mimetypes.guess_type("foo.html")
""", monkeypatch, True)
    assert env["r"] == ("text/html", None)


def test_guess_type_html_ffi(monkeypatch):
    env = run("""
import mimetypes
r = mimetypes.guess_type("foo.html")
""", monkeypatch, False)
    # EL's FFI boundary converts Python tuples to EL lists (an
    # established, documented divergence elsewhere in this codebase).
    assert list(env["r"]) == ["text/html", None]


def test_guess_type_with_encoding_pure(monkeypatch):
    env = run("""
import mimetypes
r = mimetypes.guess_type("archive.tar.gz")
""", monkeypatch, True)
    assert env["r"] == ("application/x-tar", "gzip")


def test_guess_type_tgz_pure(monkeypatch):
    # Regression: guess_type used to resolve encodings_map before
    # suffix_map, so a compound suffix like ".tgz" never got rewritten
    # to ".tar.gz" before the encodings_map check ran, and the whole
    # thing fell through to the wrong types_map entry with no encoding
    # at all. Real Python's mimetypes.guess_type("foo.tgz") returns
    # ("application/x-tar", "gzip").
    env = run("""
import mimetypes
r = mimetypes.guess_type("foo.tgz")
""", monkeypatch, True)
    assert env["r"] == ("application/x-tar", "gzip")


def test_guess_type_svgz_pure(monkeypatch):
    env = run("""
import mimetypes
r = mimetypes.guess_type("foo.svgz")
""", monkeypatch, True)
    assert env["r"] == ("image/svg+xml", "gzip")


def test_guess_extension_pure(monkeypatch):
    env = run("""
import mimetypes
r = mimetypes.guess_extension("text/html")
""", monkeypatch, True)
    assert env["r"] == ".html"


def test_add_type_pure(monkeypatch):
    env = run("""
import mimetypes
mimetypes.add_type("application/x-custom", ".custom")
r = mimetypes.guess_type("thing.custom")
""", monkeypatch, True)
    assert env["r"] == ("application/x-custom", None)
