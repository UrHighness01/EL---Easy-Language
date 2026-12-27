"""Regression test: selectors module had no implementation at all
(neither pure nor FFI) - `import selectors` failed with
"Module 'selectors' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_event_constants(monkeypatch):
    env = run("""
import selectors
r1 = selectors.EVENT_READ
r2 = selectors.EVENT_WRITE
""", monkeypatch)
    assert env["r1"] == 1
    assert env["r2"] == 2


def test_default_selector_register_and_get_map(monkeypatch):
    # EL's socket wrapper (ELSocket) has no socketpair()/os.pipe()
    # equivalent to supply a real readable fd, and ELSocket itself
    # isn't a raw Python socket object selectors can call fileno() on,
    # so this exercises register()/get_map()/unregister()/close()
    # plumbing directly against this process's own stdin fd (always
    # open, well-known fileno 0) rather than driving a real
    # I/O-ready select() event.
    env = run("""
import selectors

sel = selectors.SelectSelector()
key = sel.register(0, selectors.EVENT_READ, "mydata")
r1 = key.data
r2 = len(sel.get_map())
sel.unregister(0)
r3 = len(sel.get_map())
sel.close()
""", monkeypatch)
    assert env["r1"] == "mydata"
    assert env["r2"] == 1
    assert env["r3"] == 0
