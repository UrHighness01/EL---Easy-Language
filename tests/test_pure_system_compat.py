"""Tests for system and compat modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_system_username(monkeypatch):
    env = run("import system\nu = system.username()", monkeypatch)
    assert env["u"] is not None

def test_system_home(monkeypatch):
    env = run("import system\nh = system.home_dir()\ns = len(h) > 0", monkeypatch)
    assert env["s"] is True

def test_system_pid(monkeypatch):
    env = run("import system\np = system.pid()", monkeypatch)
    assert env["p"] > 0

def test_compat_py_version(monkeypatch):
    env = run("import compat\nv = compat.py_version()", monkeypatch)
    assert "3" in env["v"] or "2" in env["v"]

def test_compat_is_py3(monkeypatch):
    env = run("import compat\nv = compat.is_py3()", monkeypatch)
    assert env["v"] is not None

def test_compat_ensure_list(monkeypatch):
    env = run("import compat\nr1 = compat.ensure_list([1])\nr2 = compat.ensure_list(\"a\")\nc1 = len(r1)\nc2 = len(r2)", monkeypatch)
    assert env["c1"] == 1 and env["c2"] == 1

def test_compat_to_int(monkeypatch):
    env = run("import compat\nr1 = compat.to_int(\"42\")\nr2 = compat.to_int(\"abc\", -1)", monkeypatch)
    assert env["r1"] == 42 and env["r2"] == -1
