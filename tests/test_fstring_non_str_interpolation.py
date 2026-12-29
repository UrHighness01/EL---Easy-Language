"""f-string interpolation of non-str values mixed with literal text.

The parser merges adjacent Literal parts of an InterpString (boundary
between concatenated string tokens). It previously merged ANY adjacent
Literal, including a non-FormattedValue expression part that happened to
parse to a Literal (e.g. `f"a{1}b"`'s `1` -> Literal(1)):
  - `f"a{1}b"` crashed the parser: TypeError can only concatenate str
    (not "int") to str
  - `f"{1}{2}"` merged int+int and produced '3' instead of '12'
Non-FormattedValue expression parts must be stringified at eval time
(they are, via _el_str) - only real str literal text should be merged.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_int_between_literal_text():
    assert run('r = f"a{1}b"')["r"] == "a1b"


def test_int_before_literal_text():
    assert run('r = f"{1}b"')["r"] == "1b"


def test_int_after_literal_text():
    assert run('r = f"a{1}"')["r"] == "a1"


def test_two_int_fields_do_not_merge_numerically():
    assert run('r = f"{1}{2}"')["r"] == "12"


def test_float_and_bool_interpolation():
    env = run('r = [f"a{1.5}b", f"a{true}b", f"a{null}b"]')
    assert env["r"] == ["a1.5b", "aTrueb", "aNoneb"]


def test_expression_with_arithmetic():
    env = run("""
x = 3
r = f"{x} squared is {x*x}"
""")
    assert env["r"] == "3 squared is 9"


def test_triple_quoted_fstring_with_non_str():
    assert run('r = f"""a{1}b"""')["r"] == "a1b"


def test_adjacent_fstrings_with_non_str_values():
    env = run("""
x = 1
r = f"a{x}" f"b{2}"
""")
    assert env["r"] == "a1b2"


def test_conversion_and_spec_still_work():
    env = run('r = [f"{1!r}", f"{1:05d}", f"{1.5:>5}"]')
    assert env["r"] == ["1", "00001", "  1.5"]


def test_str_literal_fields_still_merge_correctly():
    assert run('r = f"{\"a\"}{\"b\"}"')["r"] == "ab"
