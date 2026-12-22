"""Tests for pure EL tar module (pure_stdlib/tar.el).

These validate against Python's own `tarfile` module as an independent
oracle, to prove the output is a genuine, interoperable POSIX ustar
archive -- not just a tar-shaped block of padding.
"""
from __future__ import annotations
import io
import tarfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def _as_bytes(s: str) -> bytes:
    return s.encode("latin1")


def test_create_member_is_512_aligned(monkeypatch):
    env = run("""import tar
m = tar.create_member("a.txt", "hi")
""", monkeypatch)
    assert len(env["m"]) % 512 == 0
    assert len(env["m"]) >= 512


def test_create_archive_single_file_roundtrip(monkeypatch):
    env = run("""import tar
arc = tar.create_archive([["hello.txt", "hi there"]])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        names = t.getnames()
        assert names == ["hello.txt"]
        member = t.getmember("hello.txt")
        assert member.size == 8
        assert t.extractfile(member).read() == b"hi there"


def test_create_archive_multiple_files(monkeypatch):
    env = run("""import tar
arc = tar.create_archive([["a.txt", "alpha content"], ["b.txt", "beta"]])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        assert sorted(t.getnames()) == ["a.txt", "b.txt"]
        assert t.extractfile("a.txt").read() == b"alpha content"
        assert t.extractfile("b.txt").read() == b"beta"


def test_create_archive_empty_file(monkeypatch):
    env = run("""import tar
arc = tar.create_archive([["empty.txt", ""]])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        member = t.getmember("empty.txt")
        assert member.size == 0
        assert t.extractfile(member).read() == b""


def test_create_archive_empty_members_list(monkeypatch):
    env = run("""import tar
arc = tar.create_archive([])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        assert t.getnames() == []


def test_create_archive_content_over_512_bytes(monkeypatch):
    long_content = "x" * 700
    env = run(f"""import tar
arc = tar.create_archive([["big.txt", "{long_content}"]])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        member = t.getmember("big.txt")
        assert member.size == 700
        assert t.extractfile(member).read() == long_content.encode()


def test_create_archive_ends_with_two_zero_blocks(monkeypatch):
    env = run("""import tar
arc = tar.create_archive([["a.txt", "hi"]])
""", monkeypatch)
    raw = _as_bytes(env["arc"])
    assert raw[-1024:] == b"\x00" * 1024
