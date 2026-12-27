"""Regression test: ssl module had no implementation at all (neither
pure nor FFI) - `import ssl` failed with "Module 'ssl' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_create_default_context(monkeypatch):
    env = run("""
import ssl
ctx = ssl.create_default_context()
r = ctx is not null
""", monkeypatch)
    assert env["r"] is True


def test_constants_present(monkeypatch):
    env = run("""
import ssl
r1 = ssl.CERT_NONE
r2 = ssl.CERT_REQUIRED
r3 = ssl.PROTOCOL_TLS_CLIENT
""", monkeypatch)
    assert env["r1"] == 0
    assert env["r2"] == 2
    assert env["r3"] == 16


def test_wrap_socket_unwraps_el_socket_wrapper():
    import socket as _real_socket
    import importlib.util
    spec = importlib.util.spec_from_file_location('ssl_el', 'el/stdlib/ssl.py')
    ssl_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ssl_mod)

    class FakeELSocket:
        def __init__(self, sock):
            self._sock = sock

    raw = _real_socket.socket(_real_socket.AF_INET, _real_socket.SOCK_STREAM)
    try:
        wrapped = FakeELSocket(raw)
        assert ssl_mod._unwrap_sock(wrapped) is raw
        assert ssl_mod._unwrap_sock(raw) is raw
    finally:
        raw.close()
