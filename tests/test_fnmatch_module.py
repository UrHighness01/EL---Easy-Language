"""Regression test: `import fnmatch` was entirely unimplemented in EL
(no el/pure_stdlib/fnmatch.el or el/stdlib/fnmatch.py existed), even
though glob.el's own internal matcher already delegated to Python's
real fnmatch module via py_import."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_fnmatch_basic_pure(monkeypatch):
    env = run("""
import fnmatch
r1 = fnmatch.fnmatch("foo.txt", "*.txt")
r2 = fnmatch.fnmatch("foo.txt", "*.py")
""", monkeypatch, True)
    assert env["r1"] is True
    assert env["r2"] is False


def test_fnmatch_basic_ffi(monkeypatch):
    env = run("""
import fnmatch
r1 = fnmatch.fnmatch("foo.txt", "*.txt")
r2 = fnmatch.fnmatch("foo.txt", "*.py")
""", monkeypatch, False)
    assert env["r1"] is True
    assert env["r2"] is False


def test_fnmatch_char_class_pure(monkeypatch):
    env = run("""
import fnmatch
r1 = fnmatch.fnmatch("abc", "a[a-c]c")
r2 = fnmatch.fnmatch("a-c", "a[a-c]c")
r3 = fnmatch.fnmatch("abc", "a[!x]c")
""", monkeypatch, True)
    assert env["r1"] is True
    assert env["r2"] is False
    assert env["r3"] is True


def test_fnmatch_filter_pure(monkeypatch):
    env = run("""
import fnmatch
r = fnmatch.filter(["a.txt", "b.py", "c.txt"], "*.txt")
""", monkeypatch, True)
    assert env["r"] == ["a.txt", "c.txt"]


def test_fnmatch_translate_pure(monkeypatch):
    env = run("""
import fnmatch
r = fnmatch.translate("*.txt")
""", monkeypatch, True)
    assert env["r"] == "(?s:.*\\.txt)\\Z"
