"""Tests for registry, scheduler, collections_ext modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_registry_create(monkeypatch):
    env = run("import registry\nr = registry.create()\ns = registry.size(r)", monkeypatch)
    assert env["s"] == 0

def test_registry_set_get(monkeypatch):
    env = run("import registry\nr = registry.create()\nregistry.set(r, \"k\", 42)\nv = registry.get(r, \"k\")", monkeypatch)
    assert env["v"] == 42

def test_registry_has(monkeypatch):
    env = run("import registry\nr = registry.create()\nregistry.set(r, \"x\", 1)\nh1 = registry.has(r, \"x\")\nh2 = registry.has(r, \"y\")", monkeypatch)
    assert env["h1"] is True and env["h2"] is False

def test_registry_delete(monkeypatch):
    env = run("import registry\nr = registry.create()\nregistry.set(r, \"k\", 1)\nregistry.delete(r, \"k\")\nh = registry.has(r, \"k\")", monkeypatch)
    assert env["h"] is False

def test_registry_keys(monkeypatch):
    env = run("import registry\nr = registry.create()\nregistry.set(r, \"a\", 1)\nregistry.set(r, \"b\", 2)\nks = registry.keys(r)\nc = len(ks)", monkeypatch)
    assert env["c"] == 2

def test_registry_child(monkeypatch):
    env = run("import registry\nr = registry.create()\nc = registry.child(r, \"sub\")\nregistry.set(c, \"k\", \"v\")\nv = registry.get(registry.child(r, \"sub\"), \"k\")", monkeypatch)
    assert env["v"] == "v"

def test_registry_clear(monkeypatch):
    env = run("import registry\nr = registry.create()\nregistry.set(r, \"k\", 1)\nregistry.clear(r)\ns = registry.size(r)", monkeypatch)
    assert env["s"] == 0

def test_coll_group_by(monkeypatch):
    env = run("""import collections_ext
def first_char(s):
    return s[0]
r = collections_ext.group_by(["ab", "ac", "ba"], first_char)
has_a = "a" in r
""", monkeypatch)
    assert env["has_a"] is True

def test_coll_partition(monkeypatch):
    env = run("""import collections_ext
def is_even(x):
    return x % 2 == 0
r = collections_ext.partition([1, 2, 3, 4, 5], is_even)
pc = len(r[0])
fc = len(r[1])
""", monkeypatch)
    assert env["pc"] == 2 and env["fc"] == 3

def test_coll_take(monkeypatch):
    env = run("import collections_ext\nr = collections_ext.take([1, 2, 3, 4], 2)\nc = len(r)", monkeypatch)
    assert env["c"] == 2

def test_coll_drop(monkeypatch):
    env = run("import collections_ext\nr = collections_ext.drop([1, 2, 3, 4], 2)\nc = len(r)", monkeypatch)
    assert env["c"] == 2

def test_coll_drop_negative_n(monkeypatch):
    env = run("import collections_ext\nr = collections_ext.drop([1, 2, 3, 4], -2)", monkeypatch)
    assert env["r"] == [1, 2, 3, 4]

def test_coll_zip_with(monkeypatch):
    env = run("""import collections_ext
def add(a, b):
    return a + b
r = collections_ext.zip_with([1, 2, 3], [10, 20, 30], add)
""", monkeypatch)
    assert env["r"] == [11, 22, 33]
