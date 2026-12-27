"""Regression tests: difflib missing IS_LINE_JUNK/restore/diff_bytes/
Match/HtmlDiff; traceback missing extract_tb/format_tb/walk_tb/etc."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_difflib_is_line_junk(monkeypatch):
    env = run("""
import difflib
r = difflib.IS_LINE_JUNK("\\n")
""", monkeypatch)
    assert env["r"] is True


def test_difflib_restore(monkeypatch):
    env = run("""
import difflib
diff = list(difflib.ndiff(["a", "b"], ["a", "c"]))
r = difflib.restore(diff, 1)
""", monkeypatch)
    assert env["r"] == ["a", "b"]


def test_difflib_html_diff_class_exists(monkeypatch):
    env = run("""
import difflib
hd = difflib.HtmlDiff()
r = hasattr(hd, "make_table")
""", monkeypatch)
    assert env["r"] is True


def test_traceback_extract_tb(monkeypatch):
    env = run("""
import traceback
r = traceback.extract_tb(null)
""", monkeypatch)
    assert env["r"] == []


def test_traceback_format_list(monkeypatch):
    env = run("""
import traceback
r = traceback.format_list([])
""", monkeypatch)
    assert env["r"] == []


def test_traceback_stack_summary_class_exists(monkeypatch):
    env = run("""
import traceback
r = traceback.StackSummary.from_list([])
""", monkeypatch)
    assert list(env["r"]) == []
