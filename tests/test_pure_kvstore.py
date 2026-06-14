"""Tests for kvstore module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_kvstore_create(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nsz = kvstore.size(s)", monkeypatch)
    assert env["sz"] == 0

def test_kvstore_put_get(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"k\", 42)\nv = kvstore.get(s, \"k\")", monkeypatch)
    assert env["v"] == 42

def test_kvstore_has(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"x\", 1)\nh1 = kvstore.has(s, \"x\")\nh2 = kvstore.has(s, \"y\")", monkeypatch)
    assert env["h1"] is True and env["h2"] is False

def test_kvstore_delete(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"k\", 1)\nkvstore.delete(s, \"k\")\nh = kvstore.has(s, \"k\")", monkeypatch)
    assert env["h"] is False

def test_kvstore_keys(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"a\", 1)\nkvstore.put(s, \"b\", 2)\nks = kvstore.keys(s)\nc = len(ks)", monkeypatch)
    assert env["c"] == 2

def test_kvstore_clear(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"k\", 1)\nkvstore.clear(s)\nsz = kvstore.size(s)", monkeypatch)
    assert env["sz"] == 0

def test_kvstore_copy(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nkvstore.put(s, \"k\", 99)\ns2 = kvstore.copy(s)\nv = kvstore.get(s2, \"k\")", monkeypatch)
    assert env["v"] == 99

def test_kvstore_default(monkeypatch):
    env = run("import kvstore\ns = kvstore.create()\nv = kvstore.get(s, \"missing\", \"def\")", monkeypatch)
    assert env["v"] == "def"
