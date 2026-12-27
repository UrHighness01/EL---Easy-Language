"""Regression tests: heapq missing merge/*_max variants, copy missing
Error/error, pprint missing pp()."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_heapq_merge_pure(monkeypatch):
    env = run("""
import heapq
r = list(heapq.merge([1, 3, 5], [2, 4, 6]))
""", monkeypatch, True)
    assert env["r"] == [1, 2, 3, 4, 5, 6]


def test_heapq_merge_ffi(monkeypatch):
    env = run("""
import heapq
r = list(heapq.merge([1, 3, 5], [2, 4, 6]))
""", monkeypatch, False)
    assert env["r"] == [1, 2, 3, 4, 5, 6]


def test_heapq_max_variants_pure(monkeypatch):
    env = run("""
import heapq
h = [5, 1, 8, 3]
heapq.heapify_max(h)
top = heapq.heappop_max(h)
""", monkeypatch, True)
    assert env["top"] == 8


def test_copy_error_pure(monkeypatch):
    env = run("""
import copy
r = copy.Error
""", monkeypatch, True)
    assert env["r"] is not None


def test_copy_error_ffi(monkeypatch):
    env = run("""
import copy
r = copy.Error
""", monkeypatch, False)
    assert env["r"] is not None


def test_pprint_pp_pure(monkeypatch, capsys):
    run("""
import pprint
pprint.pp([1, 2, 3])
""", monkeypatch, True)
    captured = capsys.readouterr()
    assert "[1, 2, 3]" in captured.out
