"""Tests for pure EL crypto module (crypto.el) — SHA256, MD5, SHA1, HMAC."""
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


def test_sha256_empty(monkeypatch):
    env = run("""
import crypto
h = crypto.sha256("")
""", monkeypatch)
    assert env["h"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_sha256_hello(monkeypatch):
    env = run("""
import crypto
h = crypto.sha256("hello")
""", monkeypatch)
    assert env["h"] == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"


def test_sha256_length(monkeypatch):
    env = run("""
import crypto
h = crypto.sha256("test string")
l = len(h)
""", monkeypatch)
    assert env["l"] == 64


def test_md5_hello(monkeypatch):
    env = run("""
import crypto
h = crypto.md5("hello")
""", monkeypatch)
    assert env["h"] == "5d41402abc4b2a76b9719d911017c592"


def test_sha1_empty(monkeypatch):
    env = run("""
import crypto
h = crypto.sha1("")
l = len(h)
""", monkeypatch)
    assert env["l"] == 40


def test_compare_digest(monkeypatch):
    env = run("""
import crypto
same = crypto.compare_digest("abc", "abc")
diff = crypto.compare_digest("abc", "xyz")
""", monkeypatch)
    assert env["same"] is True
    assert env["diff"] is False


def test_hmac_sha256(monkeypatch):
    env = run("""
import crypto
h = crypto.hmac_sha256("key", "message")
l = len(h)
""", monkeypatch)
    assert env["l"] == 64
