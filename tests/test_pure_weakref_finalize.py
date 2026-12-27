"""Regression test: weakref.el lacked finalize(), WeakMethod,
getweakrefs(), and the Reference/Proxy type aliases."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_finalize_runs_once(monkeypatch):
    env = run("""
import weakref

class Foo:
    def __init__(v):
        self.v = v

log = []
def cleanup(v):
    log.append(v)

f = Foo(5)
fin = weakref.finalize(f, cleanup, f.v)
alive_before = fin.alive
fin()
alive_after = fin.alive
fin()
r = log
""", monkeypatch)
    assert env["alive_before"] is True
    assert env["alive_after"] is False
    assert env["r"] == [5]


def test_weakmethod_and_type_aliases(monkeypatch):
    env = run("""
import weakref

class Foo:
    pass

f = Foo()
m = weakref.WeakMethod(f)
r1 = m() is f
r2 = weakref.getweakrefs(f)
r3 = weakref.ReferenceType is weakref.ref
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] == []
    assert env["r3"] is True
