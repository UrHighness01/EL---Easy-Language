"""Tests for pure EL regex module (regex.el) — pattern matching."""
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


def test_search_found(monkeypatch):
    env = run("""
import regex
m = regex.search("l+", "hello world")
matched = m["matched_text"]
""", monkeypatch)
    assert env["matched"] == "ll"


def test_search_not_found(monkeypatch):
    env = run("""
import regex
m = regex.search("xyz", "hello world")
""", monkeypatch)
    assert env["m"] is None


def test_findall(monkeypatch):
    env = run("""
import regex
results = regex.findall("[0-9]+", "abc123def456")
count = len(results)
""", monkeypatch)
    assert env["count"] == 2
    assert env["results"] == ["123", "456"]


def test_sub(monkeypatch):
    env = run("""
import regex
result = regex.sub("[0-9]+", "NUM", "abc123def456")
""", monkeypatch)
    assert env["result"] == "abcNUMdefNUM"


def test_split(monkeypatch):
    env = run("""
import regex
parts = regex.split("[,;]+", "a,b;;c,d")
count = len(parts)
""", monkeypatch)
    assert env["count"] == 4
    assert env["parts"] == ["a", "b", "c", "d"]


def test_rematch_anchored(monkeypatch):
    env = run("""
import regex
m1 = regex.rematch("[a-z]+", "hello world")
m2 = regex.rematch("[0-9]+", "hello world")
""", monkeypatch)
    assert env["m1"] is not None
    assert env["m2"] is None


def test_escape(monkeypatch):
    env = run("""
import regex
r = regex.escape("a.b+c")
""", monkeypatch)
    assert "\\." in env["r"] or r"\." in env["r"]


def test_escape_output_matches_literal_text(monkeypatch):
    # Regression: escape() backslash-escapes special chars (e.g. "." ->
    # "\."), but _match_at previously had no escape handling at all, so
    # the escaped pattern required a literal backslash in the input and
    # could never match the very text it was escaped from. "\." must
    # match a literal "." (not act as the "any char" wildcard), and the
    # escaped "+" must not be treated as the one-or-more quantifier.
    env = run("""
import regex
escaped_dot = regex.escape("a.b")
m1 = regex.fullmatch(escaped_dot, "a.b")
m2 = regex.fullmatch(escaped_dot, "axb")
escaped_plus = regex.escape("1+1")
m3 = regex.fullmatch(escaped_plus, "1+1")
m4 = regex.search("a\\\\*b", "xa*by")
""", monkeypatch)
    assert env["m1"] is not None
    assert env["m1"]["matched_text"] == "a.b"
    assert env["m2"] is None
    assert env["m3"] is not None
    assert env["m4"] is not None
    assert env["m4"]["matched_text"] == "a*b"


def test_fullmatch(monkeypatch):
    env = run("""
import regex
m1 = regex.fullmatch("[a-z]+", "hello")
m2 = regex.fullmatch("[a-z]+", "hello world")
""", monkeypatch)
    assert env["m1"] is not None
    assert env["m2"] is None


def test_optional_quantifier_is_greedy(monkeypatch):
    """The `?` quantifier tried the zero-width branch before the
    one-character branch, i.e. it behaved lazily instead of greedily
    like Python's re. That made fullmatch("a?", "a") wrongly report no
    match (it only found the trivial zero-length match and then
    rejected it for not consuming the whole string), and made
    rematch/search return a zero-length match instead of consuming the
    optional character."""
    env = run("""
import regex
full_single = regex.fullmatch("a?", "a")
re_match = regex.rematch("a?", "a")
matched_text = re_match["matched_text"]
word = regex.fullmatch("colou?r", "color")
""", monkeypatch)
    assert env["full_single"] is not None
    assert env["full_single"]["matched_text"] == "a"
    assert env["matched_text"] == "a"
    assert env["word"] is not None
    assert env["word"]["matched_text"] == "color"


def test_match_alias_and_finditer(monkeypatch):
    """The pure regex module exposed only `rematch` (not re's standard
    `match` spelling) and had no `finditer` at all."""
    env = run("""
import regex
m = regex.match("[0-9]+", "123")
mt = m["matched_text"]
found = [x["matched_text"] for x in regex.finditer("[0-9]+", "a1 b22")]
""", monkeypatch)
    assert env["mt"] == "123"
    assert env["found"] == ["1", "22"]
