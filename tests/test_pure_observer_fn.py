"""Tests for pure EL observer and fn modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_observer_create(monkeypatch):
    env = run("import observer\no = observer.create()\nc = o.count()", monkeypatch)
    assert env["c"] == 0

def test_observer_subscribe_notify(monkeypatch):
    env = run("""import observer
o = observer.create()
results = []
def cb(data):
    append(results, data)
o.subscribe(cb)
o.notify("hello")
r = results[0]
c = o.count()
""", monkeypatch)
    assert env["r"] == "hello" and env["c"] == 1

def test_observer_multiple(monkeypatch):
    env = run("""import observer
o = observer.create()
results = []
def cb(data):
    append(results, data)
o.subscribe(cb)
o.notify("a")
o.notify("b")
c = len(results)
""", monkeypatch)
    assert env["c"] == 2

def test_observer_unsubscribe(monkeypatch):
    env = run("""import observer
o = observer.create()
results = []
def cb(data):
    append(results, data)
o.subscribe(cb)
o.notify("a")
o.unsubscribe(cb)
o.notify("b")
c = len(results)
""", monkeypatch)
    assert env["c"] == 1

def test_observer_clear(monkeypatch):
    env = run("""import observer
o = observer.create()
def cb(data):
    pass
o.subscribe(cb)
o.clear()
c = o.count()
""", monkeypatch)
    assert env["c"] == 0

def test_observer_observe_unobserve(monkeypatch):
    env = run("""import observer
obj = {}
def cb1(v):
    return v
def cb2(v):
    return v
observer.observe(obj, "x", cb1)
observer.observe(obj, "x", cb2)
n_before = len(obj["_observers"]["x"])
observer.unobserve(obj, "x", cb1)
n_after = len(obj["_observers"]["x"])
""", monkeypatch)
    assert env["n_before"] == 2 and env["n_after"] == 1

def test_observer_unobserve_unknown_key_noop(monkeypatch):
    env = run("""import observer
obj = {}
def cb1(v):
    return v
observer.observe(obj, "x", cb1)
observer.unobserve(obj, "y", cb1)
n = len(obj["_observers"]["x"])
""", monkeypatch)
    assert env["n"] == 1

def test_fn_identity(monkeypatch):
    env = run("import fn\nr = fn.identity(42)", monkeypatch)
    assert env["r"] == 42

def test_fn_constant(monkeypatch):
    env = run("""import fn
def identity(x):
    return x
c = fn.constant(7)(1, 2, 3)
""", monkeypatch)
    assert env["c"] == 7

def test_fn_apply_twice(monkeypatch):
    env = run("""import fn
def double(x):
    return x * 2
r = fn.apply_twice(double)(3)
""", monkeypatch)
    assert env["r"] == 12

def test_cli_status_ok(monkeypatch):
    env = run("import cli\nr = cli.status_ok(\"test\")", monkeypatch)
    assert "[OK]" in env["r"]

def test_cli_status_fail(monkeypatch):
    env = run("import cli\nr = cli.status_fail(\"err\", \"details\")", monkeypatch)
    assert "[FAIL]" in env["r"]
