"""Tests for pure EL args module (args.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_value_default_applied_when_missing(monkeypatch):
    env = run("""
import args

spec = {}
spec["--name"] = args.value("--name", default="world")
spec["--verbose"] = args.flag("--verbose")

result = args.parse(["--verbose"], spec)
name = result["--name"]
verbose = result["--verbose"]
""", monkeypatch)
    assert env["name"] == "world"
    assert env["verbose"] is True


def test_value_override_given_on_cli(monkeypatch):
    env = run("""
import args

spec = {}
spec["--name"] = args.value("--name", default="world")

result = args.parse(["--name", "alice"], spec)
name = result["--name"]
""", monkeypatch)
    assert env["name"] == "alice"


def test_flag_defaults_to_false_when_absent(monkeypatch):
    env = run("""
import args

spec = {}
spec["--verbose"] = args.flag("--verbose")

result = args.parse([], spec)
verbose = result["--verbose"]
""", monkeypatch)
    assert env["verbose"] is False


def test_positional_args_collected(monkeypatch):
    env = run("""
import args

spec = {}
spec["--name"] = args.value("--name", default="world")

result = args.parse(["foo", "--name", "bob", "bar"], spec)
positional = result["_"]
name = result["--name"]
""", monkeypatch)
    assert env["positional"] == ["foo", "bar"]
    assert env["name"] == "bob"
