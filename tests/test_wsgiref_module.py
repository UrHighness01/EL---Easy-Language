"""Regression test: wsgiref module had no implementation at all (neither
pure nor FFI) - `import wsgiref` / `import wsgiref.simple_server` failed
with "Module not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_wsgiref_imports(monkeypatch):
    env = run("""
import wsgiref
r = wsgiref.__name__
""", monkeypatch)
    assert env["r"] == "wsgiref"


def test_wsgiref_simple_server_make_server_present(monkeypatch):
    env = run("""
import wsgiref.simple_server
r = wsgiref.simple_server.make_server
""", monkeypatch)
    assert callable(env["r"])


def test_wsgiref_simple_server_wsgiserver_present(monkeypatch):
    env = run("""
import wsgiref.simple_server
r = wsgiref.simple_server.WSGIServer
""", monkeypatch)
    assert env["r"] is not None
