"""Regression test: EL had no `getopt` module at all (import getopt
raised "Module 'getopt' not found") - added el/stdlib/getopt.py as a
thin FFI wrapper around Python's real getopt module.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_getopt_parses_short_and_long_options(monkeypatch):
    env = run("""
import getopt
opts, args = getopt.getopt(["-a", "val", "--long=x", "rest"], "a:", ["long="])
r = [opts, args]
""", monkeypatch)
    assert env["r"] == [[["-a", "val"], ["--long", "x"]], ["rest"]]


def test_gnu_getopt_interleaves_positional_args(monkeypatch):
    env = run("""
import getopt
opts, args = getopt.gnu_getopt(["rest1", "-a", "val"], "a:")
r = [opts, args]
""", monkeypatch)
    assert env["r"] == [[["-a", "val"]], ["rest1"]]


def test_getopt_error_is_catchable(monkeypatch):
    env = run("""
import getopt
try:
    getopt.getopt(["--bad"], "", [])
    r = "no error"
except getopt.GetoptError as e:
    r = "caught"
""", monkeypatch)
    assert env["r"] == "caught"
