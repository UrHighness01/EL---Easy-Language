"""Tests for pure EL text_extra module (text_extra.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_reverse_str(monkeypatch):
    env = run("""
import text_extra
r = text_extra.reverse_str("hello")
""", monkeypatch)
    assert env["r"] == "olleh"


def test_is_palindrome(monkeypatch):
    env = run("""
import text_extra
a = text_extra.is_palindrome("racecar")
b = text_extra.is_palindrome("hello")
""", monkeypatch)
    assert env["a"] is True
    assert env["b"] is False


def test_swap_case(monkeypatch):
    env = run("""
import text_extra
r = text_extra.swap_case("Hello World")
""", monkeypatch)
    assert env["r"] == "hELLO wORLD"


def test_truncate(monkeypatch):
    env = run("""
import text_extra
r = text_extra.truncate("Hello World", 8, "...")
""", monkeypatch)
    assert env["r"] == "Hello..."
    assert len(env["r"]) <= 8


def test_truncate_empty_suffix(monkeypatch):
    env = run("""
import text_extra
r = text_extra.truncate("Hello World", 8, "")
""", monkeypatch)
    assert env["r"] == "Hello Wo"


def test_truncate_default_suffix(monkeypatch):
    env = run("""
import text_extra
r = text_extra.truncate("Hello World", 8)
""", monkeypatch)
    assert env["r"] == "Hello..."


def test_count_substr(monkeypatch):
    env = run("""
import text_extra
r = text_extra.count_substr("banana", "an")
""", monkeypatch)
    assert env["r"] == 2


def test_removeprefix(monkeypatch):
    env = run("""
import text_extra
r = text_extra.removeprefix("hello world", "hello ")
""", monkeypatch)
    assert env["r"] == "world"


def test_removesuffix(monkeypatch):
    env = run("""
import text_extra
r = text_extra.removesuffix("hello.txt", ".txt")
""", monkeypatch)
    assert env["r"] == "hello"


def test_zfill(monkeypatch):
    env = run("""
import text_extra
r = text_extra.zfill("42", 5)
""", monkeypatch)
    assert env["r"] == "00042"


def test_levenshtein(monkeypatch):
    env = run("""
import text_extra
d1 = text_extra.levenshtein_distance("kitten", "sitting")
d2 = text_extra.levenshtein_distance("hello", "hello")
""", monkeypatch)
    assert env["d1"] == 3
    assert env["d2"] == 0


def test_rfind(monkeypatch):
    env = run("""
import text_extra
r = text_extra.rfind_str("abcabc", "bc")
""", monkeypatch)
    assert env["r"] == 4


def test_center(monkeypatch):
    env = run("""
import text_extra
r = text_extra.center("hi", 6, "-")
""", monkeypatch)
    assert env["r"] == "--hi--"


def test_center_odd_padding_bias_matches_python(monkeypatch):
    # "ab".center(5) in real Python is '  ab ' (extra pad on the left, since
    # both the margin (3) and width (5) are odd) -- this previously always
    # put the extra padding on the right.
    env = run("""
import text_extra
r = text_extra.center("ab", 5, "")
""", monkeypatch)
    assert env["r"] == "ab".center(5)
    assert env["r"] == "  ab "
