"""Tests for trie module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_trie_insert_search(monkeypatch):
    env = run("""import trie
t = trie.create()
trie.insert(t, "hello")
r = trie.search(t, "hello")
""", monkeypatch)
    assert env["r"] is True

def test_trie_not_found(monkeypatch):
    env = run("""import trie
t = trie.create()
trie.insert(t, "hello")
r = trie.search(t, "world")
""", monkeypatch)
    assert env["r"] is False

def test_trie_starts_with(monkeypatch):
    env = run("""import trie
t = trie.create()
trie.insert(t, "hello")
r = trie.starts_with(t, "hel")
""", monkeypatch)
    assert env["r"] is True

def test_trie_starts_with_false(monkeypatch):
    env = run("""import trie
t = trie.create()
trie.insert(t, "hello")
r = trie.starts_with(t, "xyz")
""", monkeypatch)
    assert env["r"] is False

def test_trie_substring_not_word(monkeypatch):
    env = run("""import trie
t = trie.create()
trie.insert(t, "hello")
r = trie.search(t, "hel")
""", monkeypatch)
    assert env["r"] is False

def test_trie_empty(monkeypatch):
    env = run("""import trie
t = trie.create()
r = trie.search(t, "")
""", monkeypatch)
    assert env["r"] is False
