"""Regression test: dis module had no implementation at all (neither
pure nor FFI) - `import dis` failed with "Module 'dis' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dis_opname_and_opmap(monkeypatch):
    env = run("""
import dis
r = dis.opname[dis.opmap["LOAD_CONST"]]
""", monkeypatch)
    assert env["r"] == "LOAD_CONST"


def test_dis_stack_effect(monkeypatch):
    env = run("""
import dis
r = dis.stack_effect(dis.opmap["LOAD_CONST"], 0)
""", monkeypatch)
    assert env["r"] == 1


def test_dis_cmp_op_present(monkeypatch):
    env = run("""
import dis
r = len(dis.cmp_op) > 0
""", monkeypatch)
    assert env["r"] is True
