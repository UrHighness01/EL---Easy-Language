"""Tests for EL tempfile stdlib wrapper."""
from __future__ import annotations
import os
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_gettempdir():
    env = run("""
import tempfile
d = tempfile.gettempdir()
""")
    assert isinstance(env["d"], str)
    assert os.path.isdir(env["d"])


def test_mkstemp():
    env = run("""
import tempfile
path = tempfile.mkstemp(suffix=".txt")
""")
    path = env["path"]
    assert path.endswith(".txt")
    assert os.path.exists(path)
    os.unlink(path)


def test_mkdtemp():
    env = run("""
import tempfile
d = tempfile.mkdtemp(prefix="eltest_")
""")
    d = env["d"]
    assert os.path.isdir(d)
    assert "eltest_" in d
    os.rmdir(d)


def test_mkstemp_with_prefix():
    env = run("""
import tempfile
path = tempfile.mkstemp(prefix="myapp_", suffix=".log")
""")
    path = env["path"]
    assert "myapp_" in path
    assert path.endswith(".log")
    os.unlink(path)
