"""Tests for the difflib stdlib module (el/stdlib/difflib.py).

Regression coverage: the difflib module didn't exist at all - neither
el/stdlib nor el/pure_stdlib had it, so 'import difflib' always failed.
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


def test_get_close_matches():
    env = run("""
import difflib
matches = difflib.get_close_matches("apple", ["apply", "orange", "appel"])
""")
    assert env["matches"] == ["apply", "appel"]


def test_unified_diff():
    env = run("""
import difflib
d = list(difflib.unified_diff(["a", "b", "c"], ["a", "x", "c"], lineterm=""))
has_removed = false
has_added = false
for line in d:
    if line == "-b":
        has_removed = true
    if line == "+x":
        has_added = true
""")
    assert env["has_removed"] is True
    assert env["has_added"] is True


def test_ndiff():
    env = run("""
import difflib
lines = list(difflib.ndiff(["a", "b"], ["a", "c"]))
""")
    assert env["lines"] == ["  a", "- b", "+ c"]


def test_sequence_matcher_ratio():
    env = run("""
import difflib
sm = difflib.SequenceMatcher(null, "abcde", "abXde")
r = sm.ratio()
""")
    assert env["r"] == 0.8


def test_ratio_helper():
    env = run("""
import difflib
r = difflib.ratio("abcde", "abXde")
""")
    assert env["r"] == 0.8
