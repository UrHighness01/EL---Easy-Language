"""Regression test: http.server was an unreachable dotted submodule
(http.py is a flat custom module, not a package with an http.server
file reachable under it) - import http.server failed outright."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_http_server_classes_present(monkeypatch):
    env = run("""
import http.server
r1 = http.server.HTTPServer
r2 = http.server.BaseHTTPRequestHandler
r3 = http.server.SimpleHTTPRequestHandler
""", monkeypatch)
    assert env["r1"] is not None
    assert env["r2"] is not None
    assert env["r3"] is not None


def test_http_server_construct_handler_class(monkeypatch):
    env = run("""
import http.server
r = issubclass(http.server.SimpleHTTPRequestHandler, http.server.BaseHTTPRequestHandler)
""", monkeypatch)
    assert env["r"] is True
