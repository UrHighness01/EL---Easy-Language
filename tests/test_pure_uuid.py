"""Tests for pure EL uuid module (pure_stdlib/uuid.el)."""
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


def test_uuid4_format(monkeypatch):
    env = run("import uuid\nu = uuid.uuid4()\nv = uuid.is_uuid(u)", monkeypatch)
    assert env["v"] is True


def test_uuid4_unique(monkeypatch):
    env = run("import uuid\nu1 = uuid.uuid4()\nu2 = uuid.uuid4()\nd = u1 != u2", monkeypatch)
    assert env["d"] is True


def test_uuid4_length(monkeypatch):
    env = run("import uuid\nu = uuid.uuid4()\nl = len(u)", monkeypatch)
    assert env["l"] == 36


def test_uuid4_has_hyphens(monkeypatch):
    env = run("import uuid\nu = uuid.uuid4()\nh1 = u[8]\nh2 = u[13]\nh3 = u[18]\nh4 = u[23]", monkeypatch)
    assert env["h1"] == "-"
    assert env["h2"] == "-"
    assert env["h3"] == "-"
    assert env["h4"] == "-"


def test_uuid4_version_digit(monkeypatch):
    env = run("import uuid\nu = uuid.uuid4()\nv = u[14]", monkeypatch)
    assert env["v"] == "4"


def test_is_uuid_invalid(monkeypatch):
    env = run("import uuid\nv1 = uuid.is_uuid(\"not-a-uuid\")\nv2 = uuid.is_uuid(\"\")", monkeypatch)
    assert env["v1"] is False
    assert env["v2"] is False


def test_is_uuid_wrong_length(monkeypatch):
    env = run("import uuid\nv = uuid.is_uuid(\"aaaa-bbbb-cccc-dddd\")", monkeypatch)
    assert env["v"] is False
