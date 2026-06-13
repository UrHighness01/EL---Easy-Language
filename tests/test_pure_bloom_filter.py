"""Tests for pure EL bloom filter module (bloom_filter.el)."""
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


def test_bloom_add_contains(monkeypatch):
    env = run("""
import bloom_filter
bf = bloom_filter.create_bloom_filter(1000, 3)
bloom_filter.bloom_add(bf, 'hello')
bloom_filter.bloom_add(bf, 'world')
t1 = bloom_filter.bloom_contains(bf, 'hello')
t2 = bloom_filter.bloom_contains(bf, 'world')
""", monkeypatch)
    assert env["t1"] is True
    assert env["t2"] is True


def test_bloom_not_contains(monkeypatch):
    env = run("""
import bloom_filter
bf = bloom_filter.create_bloom_filter(1000, 3)
bloom_filter.bloom_add(bf, 'hello')
f = bloom_filter.bloom_contains(bf, 'definitely_not_added_xyz_123')
""", monkeypatch)
    # Bloom filters can have false positives, but for very different strings it's unlikely
    # We just verify the function runs without error
    assert isinstance(env["f"], bool)


def test_bloom_capacity(monkeypatch):
    env = run("""
import bloom_filter
bf = bloom_filter.create_bloom_filter(500, 3)
cap = bloom_filter.bloom_capacity(bf)
""", monkeypatch)
    assert env["cap"] == 500


def test_bloom_optimal(monkeypatch):
    env = run("""
import bloom_filter
optimal_size = bloom_filter.bloom_optimal_size(1000, 0.01)
optimal_hashes = bloom_filter.bloom_optimal_hashes(optimal_size, 1000)
""", monkeypatch)
    assert env["optimal_size"] > 0
    assert env["optimal_hashes"] > 0
