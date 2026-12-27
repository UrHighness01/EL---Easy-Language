"""Tests for pairing, lex_utils modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_pairs_to_dict(monkeypatch):
    env = run("import pairing\nr = pairing.pairs_to_dict([[1, \"a\"], [2, \"b\"]])\nv1 = r[1]\nv2 = r[2]", monkeypatch)
    assert env["v1"] == "a" and env["v2"] == "b"

def test_dict_to_pairs(monkeypatch):
    env = run("import pairing\nr = pairing.dict_to_pairs({\"x\": 1})\nc = len(r)", monkeypatch)
    assert env["c"] >= 1

def test_merge(monkeypatch):
    env = run("""import pairing
r = pairing.merge([{"a": 1}, {"b": 2}])
v1 = r["a"]
v2 = r["b"]
""", monkeypatch)
    assert env["v1"] == 1 and env["v2"] == 2

def test_pick(monkeypatch):
    env = run("""import pairing
d = {\"a\": 1, \"b\": 2, \"c\": 3}
r = pairing.pick(d, [\"a\", \"c\"])
has_a = \"a\" in r
has_b = \"b\" in r
""", monkeypatch)
    assert env["has_a"] is True and env["has_b"] is False

def test_omit(monkeypatch):
    env = run("""import pairing
d = {\"a\": 1, \"b\": 2, \"c\": 3}
r = pairing.omit(d, [\"b\"])
has_a = \"a\" in r
has_b = \"b\" in r
""", monkeypatch)
    assert env["has_a"] is True and env["has_b"] is False

def test_swap_keys_values(monkeypatch):
    env = run("""import pairing
r = pairing.swap_keys_values({\"a\": 1, \"b\": 2})
v1 = r[1]
v2 = r[2]
""", monkeypatch)
    assert env["v1"] == "a" and env["v2"] == "b"

def test_lex_tokenize(monkeypatch):
    env = run("import lex_utils\nr = lex_utils.tokenize(\"a b c\")", monkeypatch)
    assert len(env["r"]) == 3

def test_lex_is_identifier(monkeypatch):
    env = run("import lex_utils\nr1 = lex_utils.is_identifier(\"hello\")\nr2 = lex_utils.is_identifier(\"123\")", monkeypatch)
    assert env["r1"] is True and env["r2"] is False

def test_lex_is_number(monkeypatch):
    env = run("""import lex_utils
r1 = lex_utils.is_number(\"123\")
r2 = lex_utils.is_number(\"-12.5\")
r3 = lex_utils.is_number(\"-\")
r4 = lex_utils.is_number(\".\")
r5 = lex_utils.is_number(\"\")
""", monkeypatch)
    assert env["r1"] is True and env["r2"] is True
    assert env["r3"] is False and env["r4"] is False and env["r5"] is False
