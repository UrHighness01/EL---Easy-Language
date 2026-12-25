"""Tests for pure EL pathlib module (pure_stdlib/pathlib.el)."""
from __future__ import annotations
import os
import tempfile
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


# ── Path construction ─────────────────────────────────────────────────────────

def test_path_basic(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
s = str(p)
""", monkeypatch)
    assert env["s"] == "/tmp"


def test_path_truediv(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp") / "sub" / "file.txt"
s = str(p)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/file.txt" or env["s"] == "/tmp/sub/file.txt"


def test_path_name(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
nm = p.name
""", monkeypatch)
    assert env["nm"] == "file.txt"


def test_path_stem(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
st = p.stem
""", monkeypatch)
    assert env["st"] == "file"


def test_path_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
sf = p.suffix
""", monkeypatch)
    assert env["sf"] == ".txt"


def test_path_no_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/README")
sf = p.suffix
""", monkeypatch)
    assert env["sf"] == ""


def test_path_parent(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
par = str(p.parent)
""", monkeypatch)
    assert env["par"] == "/tmp/sub"


def test_path_parent_root(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
par = str(p.parent)
""", monkeypatch)
    assert env["par"] == "/"


def test_path_dot_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/archive.tar.gz")
sf = p.suffix
st = p.stem
""", monkeypatch)
    assert env["sf"] == ".gz"
    assert env["st"] == "archive.tar"


# ── parts ─────────────────────────────────────────────────────────────────────

def test_path_parts(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
parts = p.parts
count = len(parts)
first = parts[0]
last = parts[3]
""", monkeypatch)
    assert env["count"] == 4
    assert env["first"] == "/"
    assert env["last"] == "file.txt"


# ── with_suffix / with_name ───────────────────────────────────────────────────

def test_with_suffix(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
p2 = p.with_suffix(".md")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/file.md"


def test_with_name(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
p2 = p.with_name("other.txt")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/sub/other.txt"


# ── relative path ─────────────────────────────────────────────────────────────

def test_relative_path_basic(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("relative/path/file.txt")
s = str(p)
nm = p.name
""", monkeypatch)
    assert env["s"] == "relative/path/file.txt"
    assert env["nm"] == "file.txt"


def test_relative_path_truediv(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path(".") / "src" / "main.el"
s = str(p)
""", monkeypatch)
    assert "src" in env["s"]
    assert "main.el" in env["s"]


# ── equality ──────────────────────────────────────────────────────────────────

def test_path_eq(monkeypatch):
    env = run("""
import pathlib
p1 = pathlib.Path("/tmp/foo")
p2 = pathlib.Path("/tmp/foo")
p3 = pathlib.Path("/tmp/bar")
eq = p1 == p2
neq = p1 == p3
""", monkeypatch)
    assert env["eq"] is True
    assert env["neq"] is False


# ── exists using open() ───────────────────────────────────────────────────────

def test_path_exists_tmp(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
ex = p.exists()
""", monkeypatch)
    assert env["ex"] is True


def test_path_not_exists(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/__el_nonexistent_987654__.txt")
ex = p.exists()
""", monkeypatch)
    assert env["ex"] is False


# ── read_text / write_text ────────────────────────────────────────────────────

def test_write_and_read_text(tmp_path, monkeypatch):
    fpath = tmp_path / "test_pathlib.txt"
    env = run(f"""
import pathlib
p = pathlib.Path("{fpath}")
p.write_text("hello from pathlib")
content = p.read_text()
""", monkeypatch)
    assert env["content"] == "hello from pathlib"


# ── joinpath ──────────────────────────────────────────────────────────────────

def test_joinpath(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp")
p2 = p.joinpath("a", "b", "c.txt")
s = str(p2)
""", monkeypatch)
    assert env["s"] == "/tmp/a/b/c.txt"


# ── is_absolute ───────────────────────────────────────────────────────────────

def test_is_absolute(monkeypatch):
    env = run("""
import pathlib
p1 = pathlib.Path("/tmp/foo")
p2 = pathlib.Path("relative/path")
abs1 = p1.is_absolute()
abs2 = p2.is_absolute()
""", monkeypatch)
    assert env["abs1"] is True
    assert env["abs2"] is False


# ── anchor ────────────────────────────────────────────────────────────────────

def test_anchor(monkeypatch):
    env = run("""
import pathlib
p = pathlib.Path("/tmp/sub/file.txt")
a = p.anchor
""", monkeypatch)
    assert env["a"] == "/"


# ── as_posix ──────────────────────────────────────────────────────────────────

def test_as_posix(monkeypatch):
    # Regression test: as_posix() wasn't implemented at all ("Attribute
    # 'as_posix' not found"), despite being a plain Path method in real
    # Python (forward-slash form of the path, regardless of platform).
    env = run("""
import pathlib
p = pathlib.Path("a") / "b" / "c.txt"
s = p.as_posix()
""", monkeypatch)
    assert env["s"] == "a/b/c.txt"
