"""
Regression tests: textwrap.indent() previously (1) dropped a trailing
newline, since it split with splitlines() (which discards trailing-newline
information) and rejoined with "\n", and (2) prefixed blank
(whitespace-only) lines even with the default predicate, unlike real
Python's textwrap.indent(), whose default predicate skips lines that
consist solely of whitespace.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_indent_preserves_trailing_newline(monkeypatch):
    env = run(
        'import textwrap\nnl = chr(10)\nr = textwrap.indent("line1" + nl + "line2" + nl, "> ")',
        monkeypatch,
    )
    assert env["r"] == "> line1\n> line2\n"


def test_indent_no_trailing_newline_unaffected(monkeypatch):
    env = run(
        'import textwrap\nnl = chr(10)\nr = textwrap.indent("line1" + nl + "line2", "> ")',
        monkeypatch,
    )
    assert env["r"] == "> line1\n> line2"


def test_indent_default_predicate_skips_blank_lines(monkeypatch):
    env = run(
        'import textwrap\nnl = chr(10)\nr = textwrap.indent("line1" + nl + nl + "line2" + nl, "> ")',
        monkeypatch,
    )
    assert env["r"] == "> line1\n\n> line2\n"
