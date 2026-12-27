"""Tests for pure EL fs module (fs.el) — path manipulation."""
from __future__ import annotations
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


def test_basename(monkeypatch):
    env = run("""
import fs
r = fs.basename("/home/user/file.txt")
""", monkeypatch)
    assert env["r"] == "file.txt"


def test_dirname(monkeypatch):
    env = run("""
import fs
r = fs.dirname("/home/user/file.txt")
""", monkeypatch)
    assert env["r"] == "/home/user"


def test_basename_trailing_separator(monkeypatch):
    # Matches Python's os.path.basename: a path ending in a separator
    # has an EMPTY basename since everything after the final separator
    # is ''. Previously EL stripped trailing separators first, so this
    # wrongly returned "bar".
    env = run("""
import fs
a = fs.basename("foo/bar/")
b = fs.basename("foo/bar///")
c = fs.basename("/")
""", monkeypatch)
    assert env["a"] == ""
    assert env["b"] == ""
    assert env["c"] == ""


def test_dirname_trailing_separator(monkeypatch):
    # Matches Python's os.path.dirname: dirname("foo/bar/") == "foo/bar"
    # (the trailing separator belongs to an empty basename). Previously
    # EL stripped trailing separators before searching for the last
    # separator, so this wrongly returned "foo".
    env = run("""
import fs
a = fs.dirname("foo/bar/")
b = fs.dirname("foo/bar///")
c = fs.dirname("/")
""", monkeypatch)
    assert env["a"] == "foo/bar"
    assert env["b"] == "foo/bar"
    assert env["c"] == "/"


def test_ext(monkeypatch):
    env = run("""
import fs
r = fs.ext("file.txt")
""", monkeypatch)
    assert env["r"] == ".txt"


def test_stem(monkeypatch):
    env = run("""
import fs
r = fs.stem("archive.tar.gz")
""", monkeypatch)
    assert env["r"] == "archive.tar"


def test_ext_dotfile_no_extension(monkeypatch):
    # A name made entirely of dots up to the final dot has no real
    # extension - matches Python's os.path.splitext("..txt") == ("..txt", "").
    env = run("""
import fs
a = fs.ext("..txt")
b = fs.ext("...")
c = fs.ext("....txt")
d = fs.ext(".bashrc")
e = fs.ext("foo.")
f = fs.ext("foo..bar")
""", monkeypatch)
    assert env["a"] == ""
    assert env["b"] == ""
    assert env["c"] == ""
    assert env["d"] == ""
    assert env["e"] == "."
    assert env["f"] == ".bar"


def test_splitext_dotfile_no_extension(monkeypatch):
    env = run("""
import fs
r = fs.splitext("..txt")
""", monkeypatch)
    assert env["r"] == ("..txt", "")


def test_join_two(monkeypatch):
    env = run("""
import fs
r = fs.join("/home/user", "docs")
""", monkeypatch)
    assert env["r"] == "/home/user/docs"


def test_splitext(monkeypatch):
    env = run("""
import fs
r = fs.splitext("file.txt")
root = r[0]
ext_part = r[1]
""", monkeypatch)
    assert env["root"] == "file"
    assert env["ext_part"] == ".txt"


def test_with_suffix(monkeypatch):
    env = run("""
import fs
r = fs.with_suffix("file.txt", ".md")
""", monkeypatch)
    assert env["r"] == "file.md"


def test_isabs(monkeypatch):
    env = run("""
import fs
a = fs.isabs("/home/user")
b = fs.isabs("relative/path")
""", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False
