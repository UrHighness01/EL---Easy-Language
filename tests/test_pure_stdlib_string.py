"""Tests for pure EL string module (string.el) - verified against Python's
real string module (oracle)."""
from __future__ import annotations
import string as _oracle

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_letter_and_digit_constants_match_oracle(monkeypatch):
    env = run("""
import string
r = [string.ascii_lowercase, string.ascii_uppercase, string.ascii_letters,
     string.digits, string.hexdigits, string.octdigits]
""", monkeypatch)
    assert env["r"] == [
        _oracle.ascii_lowercase, _oracle.ascii_uppercase, _oracle.ascii_letters,
        _oracle.digits, _oracle.hexdigits, _oracle.octdigits,
    ]


def test_punctuation_whitespace_printable_match_oracle(monkeypatch):
    env = run("""
import string
r = [string.punctuation, string.whitespace, string.printable]
""", monkeypatch)
    assert env["r"] == [_oracle.punctuation, _oracle.whitespace, _oracle.printable]


def test_capwords_default_sep_matches_oracle(monkeypatch):
    env = run('import string\nr = string.capwords("  hello   world  ")\n', monkeypatch)
    assert env["r"] == _oracle.capwords("  hello   world  ") == "Hello World"


def test_capwords_custom_sep_matches_oracle(monkeypatch):
    env = run('import string\nr = string.capwords("hello-world-foo", "-")\n', monkeypatch)
    assert env["r"] == _oracle.capwords("hello-world-foo", "-") == "Hello-World-Foo"


def test_capwords_mixed_case_input_matches_oracle(monkeypatch):
    env = run('import string\nr = string.capwords("HELLO wOrLD")\n', monkeypatch)
    assert env["r"] == _oracle.capwords("HELLO wOrLD")
