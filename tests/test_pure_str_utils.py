"""Tests for str_utils module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_reverse(monkeypatch):
    env = run("import str_utils\nr = str_utils.reverse(\"abc\")", monkeypatch)
    assert env["r"] == "cba"

def test_is_palindrome(monkeypatch):
    env = run("import str_utils\nr = str_utils.is_palindrome(\"racecar\")", monkeypatch)
    assert env["r"] is True

def test_count_words(monkeypatch):
    env = run("import str_utils\nr = str_utils.count_words(\"hello world foo\")", monkeypatch)
    assert env["r"] == 3

def test_truncate(monkeypatch):
    env = run("import str_utils\nr = str_utils.truncate(\"hello world\", 8)", monkeypatch)
    assert "..." in env["r"]

def test_truncate_max_len_smaller_than_suffix(monkeypatch):
    env = run("import str_utils\nr = str_utils.truncate(\"hello world\", 1)", monkeypatch)
    assert len(env["r"]) <= 1

def test_truncate_max_len_equal_suffix_len(monkeypatch):
    env = run("import str_utils\nr = str_utils.truncate(\"hello world\", 3)", monkeypatch)
    assert len(env["r"]) <= 3

def test_truncate_result_never_exceeds_max_len(monkeypatch):
    for n in range(0, 10):
        env = run(f"import str_utils\nr = str_utils.truncate(\"hello world\", {n})", monkeypatch)
        assert len(env["r"]) <= max(n, 0)

def test_swap_case(monkeypatch):
    env = run("import str_utils\nr = str_utils.swap_case(\"Hello World\")", monkeypatch)
    assert env["r"] == "hELLO wORLD"

def test_capitalize(monkeypatch):
    env = run("import str_utils\nr = str_utils.capitalize(\"hello\")", monkeypatch)
    assert env["r"] == "Hello"

def test_to_camel_case(monkeypatch):
    env = run("import str_utils\nr = str_utils.to_camel_case(\"hello world foo\")", monkeypatch)
    assert env["r"] == "helloWorldFoo"

def test_to_snake_case(monkeypatch):
    env = run("import str_utils\nr = str_utils.to_snake_case(\"helloWorld\")", monkeypatch)
    assert env["r"] == "hello_world"

def test_mask(monkeypatch):
    env = run("import str_utils\nr = str_utils.mask(\"1234567890\", 4)", monkeypatch)
    assert env["r"] == "******7890"
