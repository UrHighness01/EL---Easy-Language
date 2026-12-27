"""Tests for pure EL validate module (pure_stdlib/validate.el)."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_is_email_valid(monkeypatch):
    env = run("import validate\nv = validate.is_email(\"a@b.com\")", monkeypatch)
    assert env["v"] is True

def test_is_email_no_at(monkeypatch):
    env = run("import validate\nv = validate.is_email(\"notemail\")", monkeypatch)
    assert env["v"] is False

def test_is_email_no_domain(monkeypatch):
    env = run("import validate\nv = validate.is_email(\"a@\")", monkeypatch)
    assert env["v"] is False

def test_is_email_domain_trailing_dot(monkeypatch):
    env = run("import validate\nv = validate.is_email(\"a@b.\")", monkeypatch)
    assert env["v"] is False

def test_is_url_http(monkeypatch):
    env = run("import validate\nv = validate.is_url(\"http://ex.com\")", monkeypatch)
    assert env["v"] is True

def test_is_url_https(monkeypatch):
    env = run("import validate\nv = validate.is_url(\"https://ex.com\")", monkeypatch)
    assert env["v"] is True

def test_is_url_invalid(monkeypatch):
    env = run("import validate\nv = validate.is_url(\"not-a-url\")", monkeypatch)
    assert env["v"] is False

def test_is_url_http_minimal_host(monkeypatch):
    # "http://x" is 8 chars: a 1-char host after the 7-char "http://" scheme
    # should still count as a valid (minimal) URL.
    env = run("import validate\nv = validate.is_url(\"http://x\")", monkeypatch)
    assert env["v"] is True

def test_is_url_http_scheme_only(monkeypatch):
    env = run("import validate\nv = validate.is_url(\"http://\")", monkeypatch)
    assert env["v"] is False

def test_is_url_https_scheme_only(monkeypatch):
    env = run("import validate\nv = validate.is_url(\"https://\")", monkeypatch)
    assert env["v"] is False

def test_is_ipv4_valid(monkeypatch):
    env = run("import validate\nv = validate.is_ipv4(\"192.168.1.1\")", monkeypatch)
    assert env["v"] is True

def test_is_ipv4_invalid(monkeypatch):
    env = run("import validate\nv = validate.is_ipv4(\"256.1.2.3\")", monkeypatch)
    assert env["v"] is False

def test_is_hex_color(monkeypatch):
    env = run("import validate\nv = validate.is_hex_color(\"#ff8800\")", monkeypatch)
    assert env["v"] is True

def test_is_hex_color_no_hash(monkeypatch):
    env = run("import validate\nv = validate.is_hex_color(\"ff8800\")", monkeypatch)
    assert env["v"] is False

def test_is_digit(monkeypatch):
    env = run("import validate\nv1 = validate.is_digit(\"123\")\nv2 = validate.is_digit(\"12a\")", monkeypatch)
    assert env["v1"] is True; assert env["v2"] is False

def test_is_alpha(monkeypatch):
    env = run("import validate\nv1 = validate.is_alpha(\"abc\")\nv2 = validate.is_alpha(\"ab1\")", monkeypatch)
    assert env["v1"] is True; assert env["v2"] is False

def test_length(monkeypatch):
    env = run("import validate\nv1 = validate.length(\"hi\", 1, 5)\nv2 = validate.length(\"toolong\", 1, 3)", monkeypatch)
    assert env["v1"] is True; assert env["v2"] is False

def test_matches_glob(monkeypatch):
    env = run("import validate\nv = validate.matches(\"hello.txt\", \"*.txt\")", monkeypatch)
    assert env["v"] is True

def test_matches_question(monkeypatch):
    env = run("import validate\nv = validate.matches(\"cat\", \"?at\")", monkeypatch)
    assert env["v"] is True

def test_in_range(monkeypatch):
    env = run("import validate\nv1 = validate.in_range(5, 1, 10)\nv2 = validate.in_range(15, 1, 10)", monkeypatch)
    assert env["v1"] is True; assert env["v2"] is False
