"""Escaped literal braces in f-strings: Python's '{{' -> '{' and '}}' -> '}'.

The lexer tracks brace depth to allow quotes inside {expr} fields. It
counted '{{' at top level as two nested braces, so `f"{{"` (and `f"{{x"`)
never returned depth to 0 and failed with "Unterminated interpolated
string". Treat '{{' / '}}' at depth 0 as escaped literal braces instead.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_lone_escaped_open_brace():
    assert run('r = f"{{"')["r"] == "{"


def test_escaped_open_brace_followed_by_text():
    assert run('r = f"{{x"')["r"] == "{x"


def test_lone_escaped_close_brace():
    assert run('r = f"}}"')["r"] == "}"


def test_escaped_brace_pair():
    assert run('r = f"{{}}"')["r"] == "{}"


def test_text_with_escaped_braces():
    assert run('r = f"a{{b}}c"')["r"] == "a{b}c"


def test_escaped_braces_around_expression():
    assert run('r = f"{{{1}}}"')["r"] == "{1}"


def test_escaped_braces_with_expression():
    assert run('r = f"{{x}} = {1}"')["r"] == "{x} = 1"


def test_raw_fstring_escaped_brace():
    assert run('r = rf"{{"')["r"] == "{"
    assert run('r = rf"a{{b}}c"')["r"] == "a{b}c"


def test_dict_literal_field_still_parses():
    assert run('r = f"{ {1: 2} }"')["r"] == "{1: 2}"
