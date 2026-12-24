"""Tests for the pure EL weakref module (weakref.el) - a simplified
stand-in (EL's interpreter has no access to the host's real garbage
collector, so these keep the referent alive rather than truly weak)
covering the common portable usage patterns. Previously this module
didn't exist at all: `import weakref` raised "Module 'weakref' not
found".
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_ref_returns_referent(monkeypatch):
    env = run("""
import weakref
class Foo:
    pass
f = Foo()
r = weakref.ref(f)
result = r() is f
""", monkeypatch)
    assert env["result"] is True


def test_proxy_forwards_attribute_access(monkeypatch):
    env = run("""
import weakref
class Foo:
    def __init__():
        self.x = 42
    def greet():
        return "hi"
f = Foo()
p = weakref.proxy(f)
x = p.x
greeting = p.greet()
""", monkeypatch)
    assert env["x"] == 42
    assert env["greeting"] == "hi"


def test_weak_value_dictionary(monkeypatch):
    env = run("""
import weakref
class Foo:
    pass
f = Foo()
wvd = weakref.WeakValueDictionary()
wvd["a"] = f
result = wvd["a"] is f
length = len(wvd)
""", monkeypatch)
    assert env["result"] is True
    assert env["length"] == 1


def test_weak_set(monkeypatch):
    env = run("""
import weakref
ws = weakref.WeakSet([1, 2, 3])
has_two = 2 in ws
size = len(ws)
""", monkeypatch)
    assert env["has_two"] is True
    assert env["size"] == 3
