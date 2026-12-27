"""Regression test: xmlrpc/xmlrpc.client/xmlrpc.server had no
implementation at all - import xmlrpc.client failed with
"Module 'xmlrpc.client' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_fault_class(monkeypatch):
    env = run("""
import xmlrpc.client
f = xmlrpc.client.Fault(42, "bad")
code = f.faultCode
msg = f.faultString
""", monkeypatch)
    assert env["code"] == 42
    assert env["msg"] == "bad"


def test_binary_class(monkeypatch):
    env = run("""
import xmlrpc.client
b = xmlrpc.client.Binary(b"hello")
r = b.data
""", monkeypatch)
    assert env["r"] == b"hello"


def test_dumps_loads_roundtrip(monkeypatch):
    env = run("""
import xmlrpc.client
dumped = xmlrpc.client.dumps((1, "a"), "myMethod")
result, method = xmlrpc.client.loads(dumped)
""", monkeypatch)
    assert env["result"] == [1, "a"]
    assert env["method"] == "myMethod"


def test_xmlrpc_server_reachable(monkeypatch):
    env = run("""
import xmlrpc.server
r = xmlrpc.server.SimpleXMLRPCServer is not null
""", monkeypatch)
    assert env["r"] is True
