"""Regression test: pkgutil module had no implementation at all -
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


def test_pkgutil_has_core_functions(monkeypatch):
    env = run("""
import pkgutil
r1 = hasattr(pkgutil, "walk_packages")
r2 = hasattr(pkgutil, "iter_modules")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is True


def test_pkgutil_iter_modules_returns_results(monkeypatch):
    env = run("""
import pkgutil
mods = list(pkgutil.iter_modules())
r = len(mods) > 0
""", monkeypatch)
    assert env["r"] is True
