"""Tests for the pure EL pprint module (pprint.el) - a simplified
stand-in for Python's pprint, documented as such; tests check sensible
behavior (sorted keys, fits-on-one-line vs multi-line fallback) rather
than byte-exact match with real pprint's more elaborate layout.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_pformat_short_dict_fits_one_line(monkeypatch):
    env = run("""
import pprint
r = pprint.pformat({"a": 1, "b": 2})
""", monkeypatch)
    assert env["r"] == "{'a': 1, 'b': 2}"


def test_pformat_sorts_dict_keys(monkeypatch):
    env = run("""
import pprint
r = pprint.pformat({"zebra": 1, "apple": 2})
""", monkeypatch)
    assert r"a" in env["r"]
    assert env["r"].index("'apple'") < env["r"].index("'zebra'")


def test_pformat_long_dict_goes_multiline(monkeypatch):
    env = run("""
import pprint
r = pprint.pformat({"zebra": 1, "apple": 2, "mango": 3, "very_long_key_name_here": [1,2,3,4,5,6,7,8,9,10]})
r_has_newline = "\\n" in r
"""
    , monkeypatch)
    assert env["r_has_newline"] is True
    assert "apple" in env["r"]
    assert "zebra" in env["r"]


def test_pprint_prints_result(capsys, monkeypatch):
    run("""
import pprint
pprint.pprint([1, 2, 3])
""", monkeypatch)
    assert capsys.readouterr().out.strip() == "[1, 2, 3]"


def test_pformat_empty_containers(monkeypatch):
    env = run("""
import pprint
r_dict = pprint.pformat({})
r_list = pprint.pformat([])
""", monkeypatch)
    assert env["r_dict"] == "{}"
    assert env["r_list"] == "[]"
