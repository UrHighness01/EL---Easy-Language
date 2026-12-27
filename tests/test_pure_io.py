"""Tests for pure EL io module (pure_stdlib/io.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


# ── StringIO ──────────────────────────────────────────────────────────────────

def test_write_and_getvalue(monkeypatch):
    env = run("""
import io
buf = io.StringIO("")
buf.write("hello")
buf.write(" world")
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == "hello world"


def test_read_all(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello world")
content = buf.read()
""", monkeypatch)
    assert env["content"] == "hello world"


def test_readline(monkeypatch):
    env = run("""
import io
buf = io.StringIO("line1\\nline2\\nline3")
l1 = buf.readline()
l2 = buf.readline()
l3 = buf.readline()
l4 = buf.readline()
""", monkeypatch)
    assert env["l1"] == "line1\n"
    assert env["l2"] == "line2\n"
    assert env["l3"] == "line3"
    assert env["l4"] == ""


def test_read_with_size(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello world")
part = buf.read(5)
rest = buf.read()
""", monkeypatch)
    assert env["part"] == "hello"
    assert env["rest"] == " world"


def test_seek_tell(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello world")
buf.seek(6)
pos = buf.tell()
rest = buf.read()
""", monkeypatch)
    assert env["pos"] == 6
    assert env["rest"] == "world"


def test_truncate(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello world")
buf.truncate(5)
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == "hello"


def test_truncate_returns_new_size(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello world")
buf.seek(3)
r1 = buf.truncate()
r2 = buf.truncate(2)
r3 = buf.truncate(100)
pos = buf.tell()
""", monkeypatch)
    assert env["r1"] == 3
    assert env["r2"] == 2
    assert env["r3"] == 100
    # truncate() must not move the stream position.
    assert env["pos"] == 3


def test_bytesio_truncate_returns_new_size(monkeypatch):
    env = run("""
import io
buf = io.BytesIO(b"hello world")
buf.seek(3)
r1 = buf.truncate()
r2 = buf.truncate(2)
r3 = buf.truncate(100)
pos = buf.tell()
""", monkeypatch)
    assert env["r1"] == 3
    assert env["r2"] == 2
    assert env["r3"] == 100
    assert env["pos"] == 3


def test_writelines(monkeypatch):
    env = run("""
import io
buf = io.StringIO("")
buf.writelines(["a", "b", "c"])
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == "abc"


def test_empty(monkeypatch):
    env = run("""
import io
buf = io.StringIO("")
content = buf.read()
""", monkeypatch)
    assert env["content"] == ""


def test_write_then_read(monkeypatch):
    env = run("""
import io
buf = io.StringIO("")
buf.write("stored data")
buf.seek(0)
result = buf.read()
""", monkeypatch)
    assert env["result"] == "stored data"


def test_readlines(monkeypatch):
    env = run("""
import io
buf = io.StringIO("a\\nb\\nc")
lines = buf.readlines()
count = len(lines)
""", monkeypatch)
    assert env["count"] == 3


def test_len(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello")
n = len(buf)
""", monkeypatch)
    assert env["n"] == 5


def test_str(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello")
s = str(buf)
""", monkeypatch)
    assert env["s"] == "hello"


def test_closed_property(monkeypatch):
    env = run("""
import io
buf = io.StringIO("test")
c1 = buf.closed
buf.close()
c2 = buf.closed
""", monkeypatch)
    assert env["c1"] is False
    assert env["c2"] is True


def test_context_manager(monkeypatch):
    env = run("""
import io
with io.StringIO("ctx data") as f:
    content = f.read()
    c1 = f.closed
c2 = f.closed
""", monkeypatch)
    assert env["content"] == "ctx data"
    assert env["c1"] is False
    assert env["c2"] is True


def test_stringio_iteration(monkeypatch):
    # Regression test: io.StringIO had no __iter__/__next__, so real
    # Python's file-object iteration protocol ("for line in buf") raised
    # "'_StringIO' object is not iterable" instead of yielding lines.
    env = run("""
import io
buf = io.StringIO("a\\nb\\nc")
lines = []
for line in buf:
    lines = lines + [line]
count = len(lines)
""", monkeypatch)
    assert env["count"] == 3
    assert env["lines"] == ["a\n", "b\n", "c"]


def test_flush(monkeypatch):
    env = run("""
import io
buf = io.StringIO("hello")
buf.flush()
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == "hello"


# ── BytesIO ───────────────────────────────────────────────────────────────────

def test_bytesio_write_and_getvalue(monkeypatch):
    # Regression test: io.BytesIO wasn't implemented at all ("Attribute
    # 'BytesIO' not found"), despite real Python's io module exposing
    # both StringIO and BytesIO.
    env = run("""
import io
buf = io.BytesIO()
buf.write(b"hello ")
buf.write(b"world")
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == b"hello world"


def test_bytesio_read_and_seek(monkeypatch):
    env = run("""
import io
bio = io.BytesIO(b"abcdef")
first = bio.read(3)
bio.seek(0)
all_ = bio.read()
""", monkeypatch)
    assert env["first"] == b"abc"
    assert env["all_"] == b"abcdef"


def test_bytesio_readline_and_closed(monkeypatch):
    env = run("""
import io
bio = io.BytesIO(b"line1\\nline2\\n")
l1 = bio.readline()
l2 = bio.readline()
c1 = bio.closed
bio.close()
c2 = bio.closed
""", monkeypatch)
    assert env["l1"] == b"line1\n"
    assert env["l2"] == b"line2\n"
    assert env["c1"] is False
    assert env["c2"] is True


def test_bytesio_iteration(monkeypatch):
    # Same __iter__/__next__ gap as StringIO, on the BytesIO side.
    env = run("""
import io
bio = io.BytesIO(b"x\\ny\\nz")
lines = []
for line in bio:
    lines = lines + [line]
count = len(lines)
""", monkeypatch)
    assert env["count"] == 3
    assert env["lines"] == [b"x\n", b"y\n", b"z"]


def test_stringio_write_past_end_pads_with_nul(monkeypatch):
    # Real Python: seeking past the end of the buffer then writing pads
    # the gap with NUL characters instead of silently dropping it.
    env = run("""
import io
buf = io.StringIO()
buf.seek(5)
buf.write("x")
val1 = buf.getvalue()

buf2 = io.StringIO("hello")
buf2.seek(3)
buf2.write("Z")
val2 = buf2.getvalue()
""", monkeypatch)
    assert env["val1"] == "\x00\x00\x00\x00\x00x"
    assert env["val2"] == "helZo"


def test_bytesio_write_past_end_pads_with_nul(monkeypatch):
    env = run("""
import io
bio = io.BytesIO()
bio.seek(5)
bio.write(b"x")
val = bio.getvalue()
""", monkeypatch)
    assert env["val"] == b"\x00\x00\x00\x00\x00x"


def test_stringio_readline_with_size_limit(monkeypatch):
    # Real Python: readline(size) stops after `size` chars even without
    # hitting a newline, but still stops early at a newline if one comes
    # first.
    env = run("""
import io
buf = io.StringIO("hello\\nworld\\n")
part1 = buf.readline(3)
rest1 = buf.readline()
buf2 = io.StringIO("ab\\ncd\\n")
part2 = buf2.readline(10)
""", monkeypatch)
    assert env["part1"] == "hel"
    assert env["rest1"] == "lo\n"
    assert env["part2"] == "ab\n"


def test_bytesio_readline_with_size_limit(monkeypatch):
    env = run("""
import io
bio = io.BytesIO(b"hello\\nworld\\n")
part1 = bio.readline(3)
rest1 = bio.readline()
""", monkeypatch)
    assert env["part1"] == b"hel"
    assert env["rest1"] == b"lo\n"


def test_stringio_getvalue_on_closed_raises(monkeypatch):
    # Regression test: real Python raises ValueError from getvalue() once
    # the buffer is closed, just like read()/write()/seek()/etc. EL's
    # getvalue() had no _closed check and happily returned the old buffer.
    env = run("""
import io
buf = io.StringIO("data")
buf.close()
caught = false
message = ""
try:
    buf.getvalue()
except ValueError as e:
    caught = true
    message = str(e)
""", monkeypatch)
    assert env["caught"] is True
    assert "closed" in env["message"]


def test_bytesio_getvalue_on_closed_raises(monkeypatch):
    env = run("""
import io
bio = io.BytesIO(b"data")
bio.close()
caught = false
try:
    bio.getvalue()
except ValueError as e:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
