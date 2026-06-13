"""Tests for EL hashlib stdlib wrapper."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_sha256_empty():
    env = run("""
import hashlib
h = hashlib.sha256("")
""")
    assert env["h"] == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_sha256_hello():
    env = run("""
import hashlib
h = hashlib.sha256("hello")
""")
    assert env["h"] == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"


def test_md5_hello():
    env = run("""
import hashlib
h = hashlib.md5("hello")
""")
    assert env["h"] == "5d41402abc4b2a76b9719d911017c592"


def test_sha1_length():
    env = run("""
import hashlib
h = hashlib.sha1("test")
l = len(h)
""")
    assert env["l"] == 40


def test_sha512_length():
    env = run("""
import hashlib
h = hashlib.sha512("test")
l = len(h)
""")
    assert env["l"] == 128


def test_sha3_256_length():
    env = run("""
import hashlib
h = hashlib.sha3_256("test")
l = len(h)
""")
    assert env["l"] == 64


def test_blake2b_length():
    env = run("""
import hashlib
h = hashlib.blake2b("test")
l = len(h)
""")
    assert env["l"] == 128
