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

def test_kvstore_put_overwrite_size_matches_key_count(monkeypatch):
    # size() previously incremented on every put(), even when overwriting
    # an existing key, so it drifted away from the real number of keys.
    env = run(
        "import kvstore\ns = kvstore.create()\n"
        "kvstore.put(s, \"a\", 1)\nkvstore.put(s, \"a\", 2)\nkvstore.put(s, \"b\", 3)\n"
        "sz = kvstore.size(s)\nkc = len(kvstore.keys(s))\nv = kvstore.get(s, \"a\")",
        monkeypatch,
    )
    assert env["sz"] == 2
    assert env["kc"] == 2
    assert env["v"] == 2

def test_kvstore_update_overwrite_size_matches_key_count(monkeypatch):
    # update() had the same bug: it bumped _count for every key merged in,
    # even ones that already existed in the target store.
    env = run(
        "import kvstore\n"
        "s = kvstore.create()\nkvstore.put(s, \"a\", 1)\n"
        "o = kvstore.create()\nkvstore.put(o, \"a\", 2)\nkvstore.put(o, \"b\", 3)\n"
        "kvstore.update(s, o)\n"
        "sz = kvstore.size(s)\nkc = len(kvstore.keys(s))",
        monkeypatch,
    )
    assert env["sz"] == 2
    assert env["kc"] == 2
