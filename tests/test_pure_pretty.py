"""Tests for pure EL pretty module (pure_stdlib/pretty.el)."""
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


def test_format_string(monkeypatch):
    env = run("import pretty\nr = pretty.format(\"hello\")", monkeypatch)
    assert env["r"] == '"hello"'


def test_format_int(monkeypatch):
    env = run("import pretty\nr = pretty.format(42)", monkeypatch)
    assert env["r"] == "42"


def test_format_null(monkeypatch):
    env = run("import pretty\nr = pretty.format(null)", monkeypatch)
    assert env["r"] == "null"


def test_format_bool(monkeypatch):
    env = run("import pretty\nr = pretty.format(true)", monkeypatch)
    assert "true" in env["r"] or "True" in env["r"]


def test_format_list(monkeypatch):
    env = run("import pretty\nr = pretty.format([1, 2, 3])", monkeypatch)
    assert "[" in env["r"]
    assert "1" in env["r"]
    assert "]" in env["r"]


def test_format_dict(monkeypatch):
    env = run("import pretty\nr = pretty.format({\"a\": 1})", monkeypatch)
    assert "{" in env["r"]
    assert "a" in env["r"]
    assert "}" in env["r"]


def test_format_empty_list(monkeypatch):
    env = run("import pretty\nr = pretty.format([])", monkeypatch)
    assert env["r"] == "[]"


def test_format_empty_dict(monkeypatch):
    env = run("import pretty\nr = pretty.format({})", monkeypatch)
    assert env["r"] == "{}"


def test_short_truncates(monkeypatch):
    env = run("import pretty\nr = pretty.short([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20], 10)", monkeypatch)
    assert len(env["r"]) <= 10
    assert env["r"].endswith("...")


def test_short_respects_max_len(monkeypatch):
    # Regression: short() used to append "..." on top of a full
    # max_len-sized slice, so the result was max_len + 3 chars long.
    env = run("import pretty\nr = pretty.short(\"abcdefghij\", 5)", monkeypatch)
    assert len(env["r"]) == 5
    assert env["r"] == "\"a..."


def test_short_max_len_too_small_for_suffix(monkeypatch):
    env = run("import pretty\nr = pretty.short(\"abcdefgh\", 2)", monkeypatch)
    assert len(env["r"]) == 2


def test_short_short(monkeypatch):
    env = run("import pretty\nr = pretty.short(\"hi\", 80)", monkeypatch)
    assert env["r"] == '"hi"'


def test_nested(monkeypatch):
    env = run("""import pretty
r = pretty.format({"items": [1, {"x": 2}]})
""", monkeypatch)
    assert "{" in env["r"]
    assert "items" in env["r"]
    assert "x" in env["r"]
