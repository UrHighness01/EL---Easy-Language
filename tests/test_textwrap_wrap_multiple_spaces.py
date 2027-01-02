"""
Regression test: textwrap.wrap()/fill() previously used split(s, " "),
which produced empty "words" for each extra space in a run of multiple
consecutive spaces, leaking raw unaccounted trailing spaces into the
wrapped output lines instead of collapsing them like a normal
whitespace-aware word split.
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


def test_wrap_collapses_multiple_spaces_no_trailing_garbage(monkeypatch):
    env = run(
        'import textwrap\nr = textwrap.wrap("a    b    c", 5)',
        monkeypatch,
    )
    for line in env["r"]:
        assert line == line.rstrip(), f"line has trailing whitespace: {line!r}"


def test_wrap_multiple_spaces_still_produces_all_words(monkeypatch):
    env = run(
        'import textwrap\nr = textwrap.wrap("a    b    c", 5)',
        monkeypatch,
    )
    assert "".join(env["r"]).replace(" ", "") == "abc"


def test_fill_multiple_spaces_no_trailing_garbage(monkeypatch):
    env = run(
        'import textwrap\nr = textwrap.fill("a    b    c", 5)',
        monkeypatch,
    )
    for line in env["r"].split("\n"):
        assert line == line.rstrip()
