"""Regression test: runpy module had no implementation at all -
neither pure EL nor FFI."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_runpy_has_core_functions(monkeypatch):
    env = run("""
import runpy
r1 = hasattr(runpy, "run_module")
r2 = hasattr(runpy, "run_path")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is True


def test_runpy_run_module_executes_module(monkeypatch):
    env = run("""
import runpy
ns = runpy.run_module("heapq", run_name="__not_main__")
r = "heappush" in ns
""", monkeypatch)
    assert env["r"] is True
