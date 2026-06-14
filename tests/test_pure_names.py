"""Tests for names module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_first_name(monkeypatch):
    env = run("import random_pure\nimport names\nr = random_pure.create(1)\nf = names.first_name(r)\nok = len(f) > 0", monkeypatch)
    assert env["ok"] is True

def test_last_name(monkeypatch):
    env = run("import random_pure\nimport names\nr = random_pure.create(2)\nl = names.last_name(r)\nok = len(l) > 0", monkeypatch)
    assert env["ok"] is True

def test_full_name_has_space(monkeypatch):
    env = run("import random_pure\nimport names\nr = random_pure.create(3)\nn = names.full_name(r)\nh = \" \" in n", monkeypatch)
    assert env["h"] is True

def test_full_name_parts(monkeypatch):
    env = run("import random_pure\nimport names\nr = random_pure.create(4)\nn = names.full_name(r)\nparts = split(n, \" \")\nc = len(parts)", monkeypatch)
    assert env["c"] == 2

def test_deterministic_seed(monkeypatch):
    env = run("import random_pure\nimport names\nr1 = random_pure.create(42)\nn1 = names.first_name(r1)\nr2 = random_pure.create(42)\nn2 = names.first_name(r2)\neq = n1 == n2", monkeypatch)
    assert env["eq"] is True
