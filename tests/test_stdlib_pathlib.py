"""Tests for pathlib stdlib module — Path(x)/y OOP interface."""
from __future__ import annotations
import os
import tempfile
import pathlib as _pathlib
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


# ── Path construction ─────────────────────────────────────────────────────────

def test_path_basic():
    env = run("""
import pathlib
p = pathlib.Path('/tmp')
s = str(p)
""")
    assert env["s"] == "/tmp"


def test_path_truediv_join():
    env = run("""
import pathlib
p = pathlib.Path('/tmp') / 'subdir' / 'file.txt'
s = str(p)
""")
    assert env["s"] == "/tmp/subdir/file.txt"


def test_path_name():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
nm = p.name
""")
    assert env["nm"] == "file.txt"


def test_path_stem():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
st = p.stem
""")
    assert env["st"] == "file"


def test_path_suffix():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
sf = p.suffix
""")
    assert env["sf"] == ".txt"


def test_path_parent():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
par = str(p.parent)
""")
    assert env["par"] == "/tmp/subdir"


def test_path_exists_tmp():
    env = run("""
import pathlib
p = pathlib.Path('/tmp')
ex = p.exists()
""")
    assert env["ex"] is True


def test_path_not_exists():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/__el_no_such_file_9876543210__.txt')
ex = p.exists()
""")
    assert env["ex"] is False


def test_path_is_dir():
    env = run("""
import pathlib
p = pathlib.Path('/tmp')
d = p.is_dir()
""")
    assert env["d"] is True


def test_path_is_file():
    with tempfile.NamedTemporaryFile(delete=False) as f:
        fname = f.name
    try:
        env = run(f"""
import pathlib
p = pathlib.Path('{fname}')
result = p.is_file()
""")
        assert env["result"] is True
    finally:
        os.unlink(fname)


def test_path_glob():
    env = run("""
import pathlib
p = pathlib.Path('/tmp')
files = []
for f in p.glob('*'):
    files = files + [str(f)]
count = len(files)
""")
    assert env["count"] > 0


def test_path_with_suffix():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/file.txt')
p2 = p.with_suffix('.py')
s = str(p2)
""")
    assert env["s"] == "/tmp/file.py"


def test_path_with_name():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
p2 = p.with_name('other.md')
s = str(p2)
""")
    assert env["s"] == "/tmp/subdir/other.md"


def test_path_parts():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/subdir/file.txt')
parts_list = []
for part in p.parts:
    parts_list = parts_list + [part]
""")
    assert env["parts_list"] == ["/", "tmp", "subdir", "file.txt"]


def test_path_read_write_text(tmp_path):
    """Path.write_text / read_text round-trip."""
    fpath = str(tmp_path / "hello.txt")
    env = run(f"""
import pathlib
p = pathlib.Path('{fpath}')
p.write_text('hello EL')
content = p.read_text()
""")
    assert env["content"] == "hello EL"


def test_path_mkdir_rmdir(tmp_path):
    newdir = str(tmp_path / "newdir")
    env = run(f"""
import pathlib
p = pathlib.Path('{newdir}')
p.mkdir()
ex = p.exists()
p.rmdir()
ex2 = p.exists()
""")
    assert env["ex"] is True
    assert env["ex2"] is False


def test_path_str_conversion():
    env = run("""
import pathlib
p = pathlib.Path('/tmp/file.txt')
s = str(p)
""")
    assert env["s"] == "/tmp/file.txt"
