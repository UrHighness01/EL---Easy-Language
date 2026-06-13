"""Tests for open() / file I/O in EL."""
import os
import pytest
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


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


# ── Text mode — write then read ───────────────────────────────────────────────

def test_write_and_read_text(tmp_path):
    p = str(tmp_path / "hello.txt")
    run(f"""
with open("{p}", "w") as f:
    f.write("Hello, EL!")
""")
    with open(p) as f:
        assert f.read() == "Hello, EL!"


def test_read_text(tmp_path):
    p = str(tmp_path / "read.txt")
    with open(p, "w") as f:
        f.write("line content")
    env = run(f"""
with open("{p}", "r") as f:
    content = f.read()
""")
    assert env["content"] == "line content"


def test_readline(tmp_path):
    p = str(tmp_path / "lines.txt")
    with open(p, "w") as f:
        f.write("first\nsecond\nthird\n")
    env = run(f"""
with open("{p}", "r") as f:
    first = f.readline()
    second = f.readline()
""")
    assert env["first"] == "first\n"
    assert env["second"] == "second\n"


def test_readlines(tmp_path):
    p = str(tmp_path / "readlines.txt")
    with open(p, "w") as f:
        f.write("a\nb\nc\n")
    env = run(f"""
with open("{p}", "r") as f:
    lines = f.readlines()
""")
    assert env["lines"] == ["a\n", "b\n", "c\n"]


def test_write_multiple(tmp_path):
    p = str(tmp_path / "multi.txt")
    run(f"""
with open("{p}", "w") as f:
    f.write("line1" + chr(10))
    f.write("line2" + chr(10))
""")
    with open(p) as f:
        assert f.read() == "line1\nline2\n"


def test_append_mode(tmp_path):
    p = str(tmp_path / "append.txt")
    with open(p, "w") as f:
        f.write("first\n")
    run(f"""
with open("{p}", "a") as f:
    f.write("second" + chr(10))
""")
    with open(p) as f:
        assert f.read() == "first\nsecond\n"


# ── Iteration over lines ──────────────────────────────────────────────────────

def test_iterate_lines(tmp_path):
    p = str(tmp_path / "iter.txt")
    with open(p, "w") as f:
        f.write("x\ny\nz\n")
    env = run(f"""
collected = []
with open("{p}", "r") as f:
    for line in f:
        append(collected, line)
""")
    assert env["collected"] == ["x\n", "y\n", "z\n"]


# ── Binary mode ───────────────────────────────────────────────────────────────

def test_write_binary(tmp_path):
    p = str(tmp_path / "bin.bin")
    run(f"""
with open("{p}", "wb") as f:
    f.write(bytes([1, 2, 3, 255]))
""")
    with open(p, "rb") as f:
        assert f.read() == bytes([1, 2, 3, 255])


def test_read_binary(tmp_path):
    p = str(tmp_path / "binread.bin")
    with open(p, "wb") as f:
        f.write(bytes([10, 20, 30]))
    env = run(f"""
with open("{p}", "rb") as f:
    data = f.read()
""")
    assert env["data"] == bytes([10, 20, 30])


# ── File is closed after with block ──────────────────────────────────────────

def test_file_closed_after_with(tmp_path):
    p = str(tmp_path / "close.txt")
    with open(p, "w") as f:
        f.write("data")
    env = run(f"""
with open("{p}", "r") as f:
    _ = f.read()
closed = f.closed
""")
    assert env["closed"] is True


# ── Without context manager ───────────────────────────────────────────────────

def test_open_and_close_manually(tmp_path):
    p = str(tmp_path / "manual.txt")
    with open(p, "w") as f:
        f.write("manual")
    env = run(f"""
f = open("{p}", "r")
content = f.read()
f.close()
""")
    assert env["content"] == "manual"


# ── seek / tell ───────────────────────────────────────────────────────────────

def test_seek_and_tell(tmp_path):
    p = str(tmp_path / "seek.txt")
    with open(p, "w") as f:
        f.write("abcdef")
    env = run(f"""
with open("{p}", "r") as f:
    _ = f.read(3)
    pos = f.tell()
    f.seek(0)
    from_start = f.read(2)
""")
    assert env["pos"] == 3
    assert env["from_start"] == "ab"


# ── name attribute ────────────────────────────────────────────────────────────

def test_file_name_attr(tmp_path):
    p = str(tmp_path / "named.txt")
    with open(p, "w") as f:
        f.write("x")
    env = run(f"""
with open("{p}", "r") as f:
    fname = f.name
""")
    assert env["fname"] == p
