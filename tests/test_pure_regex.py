"""Tests for pure EL regex module (regex.el) — pattern matching."""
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


def test_search_found(monkeypatch):
    env = run("""
import regex
m = regex.search("l+", "hello world")
matched = m["matched_text"]
""", monkeypatch)
    assert env["matched"] == "ll"


def test_search_not_found(monkeypatch):
    env = run("""
import regex
m = regex.search("xyz", "hello world")
""", monkeypatch)
    assert env["m"] is None


def test_findall(monkeypatch):
    env = run("""
import regex
results = regex.findall("[0-9]+", "abc123def456")
count = len(results)
""", monkeypatch)
    assert env["count"] == 2
    assert env["results"] == ["123", "456"]


def test_sub(monkeypatch):
    env = run("""
import regex
result = regex.sub("[0-9]+", "NUM", "abc123def456")
""", monkeypatch)
    assert env["result"] == "abcNUMdefNUM"


def test_split(monkeypatch):
    env = run("""
import regex
parts = regex.split("[,;]+", "a,b;;c,d")
count = len(parts)
""", monkeypatch)
    assert env["count"] == 4
    assert env["parts"] == ["a", "b", "c", "d"]


def test_rematch_anchored(monkeypatch):
    env = run("""
import regex
m1 = regex.rematch("[a-z]+", "hello world")
m2 = regex.rematch("[0-9]+", "hello world")
""", monkeypatch)
    assert env["m1"] is not None
    assert env["m2"] is None


def test_escape(monkeypatch):
    env = run("""
import regex
r = regex.escape("a.b+c")
""", monkeypatch)
    assert "\\." in env["r"] or r"\." in env["r"]


def test_fullmatch(monkeypatch):
    env = run("""
import regex
m1 = regex.fullmatch("[a-z]+", "hello")
m2 = regex.fullmatch("[a-z]+", "hello world")
""", monkeypatch)
    assert env["m1"] is not None
    assert env["m2"] is None
