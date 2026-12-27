"""Regression test: subprocess wrapper was missing Popen/call/getoutput/
getstatusoutput."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_call_returns_exit_code(monkeypatch):
    env = run("""
import subprocess
r = subprocess.call(["true"])
""", monkeypatch)
    assert env["r"] == 0


def test_getoutput(monkeypatch):
    env = run("""
import subprocess
r = subprocess.getoutput("echo hello")
""", monkeypatch)
    assert env["r"] == "hello"


def test_getstatusoutput(monkeypatch):
    env = run("""
import subprocess
r = subprocess.getstatusoutput("echo hi")
""", monkeypatch)
    assert env["r"] == [0, "hi"]


def test_popen_wait(monkeypatch):
    env = run("""
import subprocess
p = subprocess.Popen(["true"])
r = p.wait()
""", monkeypatch)
    assert env["r"] == 0
