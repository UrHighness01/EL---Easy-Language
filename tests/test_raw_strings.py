"""Tests for raw string literals (r"..." / r'...').

Previously unsupported at all: `r"a\\nb"` raised "Undefined variable 'r'"
since the lexer had no raw-string prefix handling -- it just treated `r`
as an identifier immediately followed by a separate string literal.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_raw_string_backslash_n_stays_literal():
    interp = run('x = r"a\\nb"\n')
    assert interp.env.get('x') == "a\\nb"


def test_raw_string_backslash_t_stays_literal():
    interp = run('x = r"a\\tb"\n')
    assert interp.env.get('x') == "a\\tb"


def test_raw_string_single_quoted():
    interp = run("x = r'a\\nb'\n")
    assert interp.env.get('x') == "a\\nb"


def test_raw_string_double_backslash_stays_literal():
    interp = run('x = r"a\\\\b"\n')
    assert interp.env.get('x') == "a\\\\b"


def test_raw_string_backslash_before_closing_quote_still_terminates():
    # Python rule: a raw string can't end in an odd number of backslashes
    # without escaping the closing quote -- the backslash is kept, but it
    # doesn't prematurely end the string.
    interp = run('x = r"end\\""\n')
    assert interp.env.get('x') == 'end\\"'


def test_raw_string_typical_regex_pattern():
    interp = run(r'x = r"\d+\.\d+"' + "\n")
    assert interp.env.get('x') == r"\d+\.\d+"


def test_variable_named_r_still_works():
    # The raw-string prefix check must not break a plain identifier
    # named exactly "r".
    interp = run("r = 5\nx = r + 1\n")
    assert interp.env.get('x') == 6


def test_unterminated_raw_string_raises():
    import pytest
    from el.lexer import LexError
    with pytest.raises(LexError):
        Lexer('x = r"never closes\n').lex()
