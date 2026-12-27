"""Regression test: an EL class implementing __fspath__ (os.PathLike
protocol) got flattened to its field dict by el_to_python before
reaching os.path.* functions, crashing with "path should be string,
bytes, os.PathLike or integer, not dict" instead of the __fspath__
result being used."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_fspath_used_by_os_path_exists():
    env = run("""
import os

class MyPath:
    def __fspath__():
        return "/tmp"

p = MyPath()
r = os.path.exists(p)
""")
    assert env["r"] is True


def test_fspath_used_by_os_path_isdir():
    env = run("""
import os

class MyPath:
    def __fspath__():
        return "/tmp"

p = MyPath()
r = os.path.isdir(p)
""")
    assert env["r"] is True


def test_fspath_nonexistent_path_returns_false():
    env = run("""
import os

class MyPath:
    def __fspath__():
        return "/tmp/this-path-should-not-exist-el-fspath-test"

p = MyPath()
r = os.path.exists(p)
""")
    assert env["r"] is False
