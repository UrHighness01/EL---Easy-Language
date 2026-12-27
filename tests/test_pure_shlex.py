"""Tests for pure EL shlex module (pure_stdlib/shlex.el).

Previously there was no pure-EL equivalent of el/stdlib/shlex.py at all --
this is a brand-new module closing a real FFI gap (shlex.split/quote/join
are pure string-processing, no OS access needed, so there was no reason
to require Python for them). Expected values are taken from Python's own
`shlex` module as an independent oracle, not derived from the EL code.
"""
from __future__ import annotations
import shlex as pyshlex
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


SPLIT_CASES = [
    "foo bar baz",
    'foo "bar baz" qux',
    "foo 'bar baz' qux",
    "foo\\ bar",
    'foo"bar"baz',
    "",
    "   ",
    '""',
    "a '' b",
    'say "hello \\"world\\""',
]


@pytest.mark.parametrize("text", SPLIT_CASES)
def test_split_matches_python_shlex(text, monkeypatch):
    expected = pyshlex.split(text)
    env = run(f"""import shlex
r = shlex.split({text!r})
""", monkeypatch)
    assert env["r"] == expected


def test_split_comments_true(monkeypatch):
    env = run("""import shlex
a = shlex.split("a#b", true)
b = shlex.split("a #b", true)
""", monkeypatch)
    assert env["a"] == pyshlex.split("a#b", comments=True)
    assert env["b"] == pyshlex.split("a #b", comments=True)


def test_split_comments_true_only_skips_to_end_of_line(monkeypatch):
    # comments=True should only drop the rest of the *line*, not every
    # subsequent line -- real Python shlex resumes tokenizing after the
    # newline.
    text = "a b # comment\nc d"
    expected = pyshlex.split(text, comments=True)
    env = run(f"""import shlex
r = shlex.split({text!r}, true)
""", monkeypatch)
    assert env["r"] == expected


def test_split_comments_false_is_default(monkeypatch):
    env = run("""import shlex
r = shlex.split("a#b")
""", monkeypatch)
    assert env["r"] == pyshlex.split("a#b")


def test_split_unterminated_double_quote_raises(monkeypatch):
    with pytest.raises(Exception):
        run('import shlex\nr = shlex.split("\\"unterminated")', monkeypatch)


def test_split_unterminated_single_quote_raises(monkeypatch):
    with pytest.raises(Exception):
        run("import shlex\nr = shlex.split(\"'unterminated\")", monkeypatch)


def test_split_trailing_backslash_raises(monkeypatch):
    # EL source: r = shlex.split("trailing\\") -- a single trailing backslash
    el_code = 'import shlex\nr = shlex.split("trailing' + chr(92) * 2 + '")'
    with pytest.raises(Exception):
        run(el_code, monkeypatch)


QUOTE_CASES = ["", "hello", "hello world", "a/b-c_d.e", "it's", "a\"b"]


@pytest.mark.parametrize("text", QUOTE_CASES)
def test_quote_matches_python_shlex(text, monkeypatch):
    expected = pyshlex.quote(text)
    env = run(f"""import shlex
r = shlex.quote({text!r})
""", monkeypatch)
    assert env["r"] == expected


def test_join_matches_python_shlex(monkeypatch):
    tokens = ["a", "b c", "d'e", ""]
    expected = pyshlex.join(tokens)
    env = run("""import shlex
r = shlex.join(["a", "b c", "d'e", ""])
""", monkeypatch)
    assert env["r"] == expected


def test_split_quote_roundtrip(monkeypatch):
    env = run("""import shlex
tokens = ["ls", "-la", "/tmp/some dir", "weird'quote"]
joined = shlex.join(tokens)
back = shlex.split(joined)
""", monkeypatch)
    assert env["back"] == env["tokens"]
