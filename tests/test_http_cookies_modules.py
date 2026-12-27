"""Regression test: http.cookies and http.cookiejar had no implementation
at all - `import http.cookies` failed with "Module not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_simple_cookie_roundtrip(monkeypatch):
    env = run("""
import http.cookies
c = http.cookies.SimpleCookie()
c["a"] = "1"
r = c.output()
""", monkeypatch)
    assert env["r"] == "Set-Cookie: a=1"


def test_cookie_error_class(monkeypatch):
    env = run("""
import http.cookies
r = http.cookies.CookieError
""", monkeypatch)
    assert env["r"] is not None


def test_cookiejar_basic(monkeypatch):
    env = run("""
import http.cookiejar
cj = http.cookiejar.CookieJar()
r = type(cj).__name__
""", monkeypatch)
    assert env["r"] == "CookieJar"
