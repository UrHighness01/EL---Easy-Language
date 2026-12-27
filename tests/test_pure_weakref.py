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


def test_weak_set_remove_pop_copy_update_clear(monkeypatch):
    """Regression: WeakSet only had add()/discard()/__contains__ etc,
    missing remove() (which must raise KeyError, unlike discard()),
    pop(), copy() and update() that real weakref.WeakSet supports.
    """
    env = run("""
import weakref
ws = weakref.WeakSet([1, 2, 3])
size_before = len(ws)

caught = false
try:
    ws.remove(99)
except KeyError:
    caught = true

ws.remove(1)
size_after_remove = len(ws)

ws2 = ws.copy()
size_copy = len(ws2)

ws.update([10, 11])
size_after_update = len(ws)

ws.clear()
size_after_clear = len(ws)
""", monkeypatch)
    assert env["size_before"] == 3
    assert env["caught"] is True
    assert env["size_after_remove"] == 2
    assert env["size_copy"] == 2
    assert env["size_after_update"] == 4
    assert env["size_after_clear"] == 0
