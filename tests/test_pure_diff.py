"""Tests for pure EL diff module (pure_stdlib/diff.el)."""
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


def test_similarity_identical(monkeypatch):
    env = run("import diff\ns = diff.similarity(\"hello\", \"hello\")", monkeypatch)
    assert abs(env["s"] - 1.0) < 0.001


def test_similarity_different(monkeypatch):
    env = run("import diff\ns = diff.similarity(\"abc\", \"xyz\")", monkeypatch)
    assert env["s"] >= 0


def test_similarity_partial(monkeypatch):
    env = run("import diff\ns = diff.similarity(\"hello\", \"heXlo\")", monkeypatch)
    assert env["s"] > 0.5


def test_ndiff(monkeypatch):
    env = run("import diff\nr = diff.ndiff(\"abc\", \"abd\")", monkeypatch)
    assert len(env["r"]) > 0


def test_unified_diff_no_changes(monkeypatch):
    env = run("""import diff
nl = chr(10)
r = diff.unified_diff("a" + nl + "b", "a" + nl + "b")
""", monkeypatch)
    assert "no changes" in env["r"]


def test_lines(monkeypatch):
    env = run("import diff\nl = diff.lines(\"a\\nb\\nc\")\ncnt = len(l)", monkeypatch)
    assert env["cnt"] == 3


def test_patch(monkeypatch):
    env = run("""import diff
nl = chr(10)
orig = "hello" + nl + "world"
patch_text = "--- a" + nl + "+++ b" + nl + "@@ -1,2 +1,2 @@" + nl + " hello" + nl + "+world!!"
r = diff.patch(orig, patch_text)
""", monkeypatch)
    assert "world" in env["r"]


def test_lcs_length(monkeypatch):
    env = run("import diff\nl = diff.lcs_length(\"abcdef\", \"acdf\")", monkeypatch)
    assert env["l"] == 4
