"""Tests for the collections.abc stdlib submodule (el/stdlib/collections/abc.py).

Regression coverage: 'import collections.abc' always failed (no such
submodule existed at all).
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_sequence_isinstance():
    env = run("""
import collections.abc
r = isinstance([1, 2], collections.abc.Sequence)
""")
    assert env["r"] is True


def test_mapping_isinstance():
    env = run("""
import collections.abc
r = isinstance({}, collections.abc.Mapping)
""")
    assert env["r"] is True


def test_iterable_isinstance_false_for_int():
    env = run("""
import collections.abc
r = isinstance(5, collections.abc.Iterable)
""")
    assert env["r"] is False
