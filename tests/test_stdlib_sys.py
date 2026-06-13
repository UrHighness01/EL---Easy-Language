"""Tests for sys stdlib module."""
from __future__ import annotations
import sys as _sys
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_version_is_string():
    env = run("""
import sys
v = sys.version
""")
    assert isinstance(env["v"], str) and len(env["v"]) > 0


def test_platform():
    env = run("""
import sys
p = sys.platform
""")
    assert env["p"] == _sys.platform


def test_getrecursionlimit():
    env = run("""
import sys
rl = sys.getrecursionlimit()
""")
    assert env["rl"] == _sys.getrecursionlimit()


def test_setrecursionlimit():
    env = run("""
import sys
sys.setrecursionlimit(500)
rl = sys.getrecursionlimit()
sys.setrecursionlimit(1000)
""")
    assert env["rl"] == 500


def test_argv_is_list():
    env = run("""
import sys
argv = sys.argv
is_list = type(argv) == type([])
""")
    assert env["is_list"] is True
