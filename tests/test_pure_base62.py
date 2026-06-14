"""Tests for pure EL base62 module (pure_stdlib/base62.el)."""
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


def test_encode_zero(monkeypatch):
    env = run("import base62\nr = base62.encode(0)", monkeypatch)
    assert env["r"] == "0"


def test_encode_one(monkeypatch):
    env = run("import base62\nr = base62.encode(1)", monkeypatch)
    assert env["r"] == "1"


def test_encode_ten(monkeypatch):
    env = run("import base62\nr = base62.encode(10)", monkeypatch)
    assert env["r"] == "A"


def test_encode_62(monkeypatch):
    env = run("import base62\nr = base62.encode(62)", monkeypatch)
    assert env["r"] == "10"


def test_encode_1000(monkeypatch):
    env = run("import base62\nr = base62.encode(1000)", monkeypatch)
    assert len(env["r"]) > 0


def test_decode_basic(monkeypatch):
    env = run("import base62\nr = base62.decode(\"A\")", monkeypatch)
    assert env["r"] == 10


def test_decode_10(monkeypatch):
    env = run("import base62\nr = base62.decode(\"10\")", monkeypatch)
    assert env["r"] == 62


def test_roundtrip(monkeypatch):
    env = run("""import base62
n = 123456789
e = base62.encode(n)
d = base62.decode(e)
eq = n == d
""", monkeypatch)
    assert env["eq"] is True


def test_random(monkeypatch):
    env = run("import base62\nr = base62.random(8)\nl = len(r)", monkeypatch)
    assert env["l"] == 8


def test_random_differs(monkeypatch):
    env = run("""import base62
r1 = base62.random(8)
r2 = base62.random(8)
d = r1 != r2
""", monkeypatch)
    assert env["d"] is True
