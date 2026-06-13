"""Tests for EL shlex stdlib wrapper."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_split_simple():
    env = run("""
import shlex
parts = shlex.split("hello world foo")
""")
    assert env["parts"] == ["hello", "world", "foo"]


def test_split_quoted():
    env = run("""
import shlex
parts = shlex.split("hello 'world foo' bar")
""")
    assert env["parts"] == ["hello", "world foo", "bar"]


def test_split_double_quoted():
    env = run("""
import shlex
parts = shlex.split("cmd --arg \\"value with spaces\\"")
""")
    assert env["parts"] == ["cmd", "--arg", "value with spaces"]


def test_quote_simple():
    env = run("""
import shlex
q = shlex.quote("hello")
""")
    assert env["q"] == "hello"


def test_quote_with_spaces():
    env = run("""
import shlex
q = shlex.quote("hello world")
""")
    assert " " not in env["q"] or env["q"].startswith("'")


def test_join():
    env = run("""
import shlex
s = shlex.join(["ls", "-la", "/tmp"])
""")
    assert env["s"] == "ls -la /tmp"
