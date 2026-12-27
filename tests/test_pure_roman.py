"""Tests for pure EL roman numerals module (pure_stdlib/roman.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_to_roman_basic(monkeypatch):
    env = run("import roman\nr = roman.to_roman(1)", monkeypatch)
    assert env["r"] == "I"


def test_to_roman_four(monkeypatch):
    env = run("import roman\nr = roman.to_roman(4)", monkeypatch)
    assert env["r"] == "IV"


def test_to_roman_nine(monkeypatch):
    env = run("import roman\nr = roman.to_roman(9)", monkeypatch)
    assert env["r"] == "IX"


def test_to_roman_1994(monkeypatch):
    env = run("import roman\nr = roman.to_roman(1994)", monkeypatch)
    assert env["r"] == "MCMXCIV"


def test_to_roman_3999(monkeypatch):
    env = run("import roman\nr = roman.to_roman(3999)", monkeypatch)
    assert env["r"] == "MMMCMXCIX"


def test_to_roman_out_of_range(monkeypatch):
    env = run("import roman\nr = roman.to_roman(0)", monkeypatch)
    assert env["r"] == ""
    env = run("import roman\nr = roman.to_roman(4000)", monkeypatch)
    assert env["r"] == ""


def test_from_roman_basic(monkeypatch):
    env = run("import roman\nr = roman.from_roman(\"I\")", monkeypatch)
    assert env["r"] == 1


def test_from_roman_1994(monkeypatch):
    env = run("import roman\nr = roman.from_roman(\"MCMXCIV\")", monkeypatch)
    assert env["r"] == 1994


def test_from_roman_lowercase(monkeypatch):
    env = run("import roman\nr = roman.from_roman(\"mcmxciv\")", monkeypatch)
    assert env["r"] == 1994


def test_roundtrip(monkeypatch):
    env = run("""import roman
n = 2748
s = roman.to_roman(n)
back = roman.from_roman(s)
""", monkeypatch)
    assert env["back"] == 2748


def test_is_valid_true(monkeypatch):
    env = run("import roman\nr = roman.is_valid(\"MCMXCIV\")", monkeypatch)
    assert env["r"] is True


def test_is_valid_false(monkeypatch):
    env = run("import roman\nr = roman.is_valid(\"ABC\")", monkeypatch)
    assert env["r"] is False


def test_is_valid_empty(monkeypatch):
    env = run("import roman\nr = roman.is_valid(\"\")", monkeypatch)
    assert env["r"] is False


def test_is_valid_rejects_repeated_symbol(monkeypatch):
    # "IIII" decomposes cleanly but is not the canonical spelling of 4
    # ("IV" is) - real Roman numerals never repeat I/X/C/M four times
    # or repeat V/L/D at all.
    env = run("import roman\nr = roman.is_valid(\"IIII\")", monkeypatch)
    assert env["r"] is False


def test_is_valid_rejects_repeated_five(monkeypatch):
    env = run("import roman\nr = roman.is_valid(\"VV\")", monkeypatch)
    assert env["r"] is False


def test_is_valid_rejects_bad_subtraction_order(monkeypatch):
    # "IM" greedily decomposes to I + M but is not a valid subtractive
    # pair; 999 is canonically "CMXCIX".
    env = run("import roman\nr = roman.is_valid(\"IM\")", monkeypatch)
    assert env["r"] is False


def test_from_roman_rejects_non_canonical(monkeypatch):
    env = run("import roman\nr = roman.from_roman(\"IIII\")", monkeypatch)
    assert env["r"] == 0
