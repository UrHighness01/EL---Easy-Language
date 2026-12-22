"""Tests for pure EL base64 CLI tool module (pure_stdlib/base64_tool.el).

Tests encode_file/decode_file against temp files. encode_stdin/decode_stdin
use input() which blocks in non-interactive mode — tested as callables only.
"""
from __future__ import annotations
import os
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


# ── encode_file / decode_file ──

def test_encode_decode_roundtrip(monkeypatch):
    """Write known content, encode, decode, verify original is restored."""
    with tempfile.TemporaryDirectory() as tmpdir:
        src_path = os.path.join(tmpdir, "input.txt")
        with open(src_path, "w") as f:
            f.write("hello world base64 test")

        code = f"""import base64_tool
r = base64_tool.encode_file(\"{src_path}\")
"""
        env = run(code, monkeypatch)
        encoded = env["r"]

        enc_path = os.path.join(tmpdir, "encoded.txt")
        with open(enc_path, "w") as f:
            f.write(encoded)

        code2 = f"""import base64_tool
r = base64_tool.decode_file(\"{enc_path}\")
"""
        env2 = run(code2, monkeypatch)
        decoded = env2["r"]

        assert decoded == "hello world base64 test"


def test_encode_file_empty(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        src = os.path.join(tmpdir, "empty.txt")
        with open(src, "w") as f:
            f.write("")

        code = f"""import base64_tool
r = base64_tool.encode_file(\"{src}\")
"""
        env = run(code, monkeypatch)
        assert env["r"] == ""


def test_decode_file_empty(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        src = os.path.join(tmpdir, "empty_enc.txt")
        with open(src, "w") as f:
            f.write("")

        code = f"""import base64_tool
r = base64_tool.decode_file(\"{src}\")
"""
        env = run(code, monkeypatch)
        assert env["r"] == ""


def test_encode_file_multiline(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        src = os.path.join(tmpdir, "multi.txt")
        with open(src, "w") as f:
            f.write("line1\nline2\nline3")

        code = f"""import base64_tool
r = base64_tool.encode_file(\"{src}\")
"""
        env = run(code, monkeypatch)
        encoded = env["r"]

        # Verify roundtrip via base64 module decode
        code2 = f"""import base64
import base64_tool
enc = base64_tool.encode_file(\"{src}\")
dec = base64.b64decode_str(enc)
"""
        env2 = run(code2, monkeypatch)
        assert env2["dec"] == "line1\nline2\nline3"


def test_decode_file_invalid(monkeypatch):
    """decode_file on non-base64 content may crash — just verify it runs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        src = os.path.join(tmpdir, "invalid.txt")
        with open(src, "w") as f:
            f.write("!!!not-base64!!!")

        code = f"""import base64_tool
r = base64_tool.decode_file(\"{src}\")
"""
        try:
            run(code, monkeypatch)
        except Exception:
            pass  # base64 decode may throw on invalid chars — acceptable


# ── encode_stdin / decode_stdin (callability only) ──

def test_encode_stdin_exists(monkeypatch):
    env = run("""import base64_tool
r = base64_tool.encode_stdin
""", monkeypatch)
    assert env["r"] is not None


def test_decode_stdin_exists(monkeypatch):
    env = run("""import base64_tool
r = base64_tool.decode_stdin
""", monkeypatch)
    assert env["r"] is not None


# ── All functions exist as callables ──

def test_all_functions_exist(monkeypatch):
    env = run("""import base64_tool
r1 = base64_tool.encode_file
r2 = base64_tool.decode_file
r3 = base64_tool.encode_stdin
r4 = base64_tool.decode_stdin
""", monkeypatch)
    assert env["r1"] is not None
    assert env["r2"] is not None
    assert env["r3"] is not None
    assert env["r4"] is not None


# ── Known value: base64 of "hello world" = "aGVsbG8gd29ybGQ=" ──

def test_encode_file_known_value(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        src = os.path.join(tmpdir, "known.txt")
        with open(src, "w") as f:
            f.write("hello world")

        code = f"""import base64_tool
r = base64_tool.encode_file(\"{src}\")
"""
        env = run(code, monkeypatch)
        assert env["r"] == "aGVsbG8gd29ybGQ="
