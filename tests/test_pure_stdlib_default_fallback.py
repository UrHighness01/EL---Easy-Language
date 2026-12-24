"""Regression test: modules that only exist under el/pure_stdlib/ (enum,
dataclasses, csv, contextlib, fractions, statistics, uuid, html, ...) used
to be completely unreachable without explicitly opting in via
EL_PURE_STDLIB=1 - 'import csv' failed outright by default, which is
surprising for such commonly-needed modules. The default module search
path now falls back to pure_stdlib (lowest priority, after '.' and
el/stdlib) whenever no el/stdlib equivalent exists.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    # tests/conftest.py defaults EL_PURE_STDLIB=1 for the whole session;
    # explicitly disable it so this test exercises the actual default
    # (no opt-in) behavior being fixed here.
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_contextlib_importable_by_default(monkeypatch):
    env = run("""
import contextlib
with contextlib.suppress(ZeroDivisionError):
    x = 1 / 0
ok = true
""", monkeypatch)
    assert env["ok"] is True


def test_enum_importable_by_default(monkeypatch):
    env = run("""
import enum
class Color(enum.Enum):
    RED = 1
    GREEN = 2
c = Color.RED
""", monkeypatch)
    assert env["c"] is not None


def test_dataclasses_importable_by_default(monkeypatch):
    env = run("""
import dataclasses

@dataclasses.dataclass
class Point:
    x: int
    y: int

p = Point(1, 2)
""", monkeypatch)
    assert env["p"].fields["x"] == 1


def test_csv_importable_by_default(monkeypatch):
    env = run("""
import csv
result = csv.writer([["a", "b"]], ',')
""", monkeypatch)
    assert "a" in env["result"] and "b" in env["result"]


def test_fractions_statistics_uuid_importable_by_default(monkeypatch):
    env = run("""
import fractions
import statistics
import uuid

frac = fractions.Fraction(1, 2)
mean_val = statistics.mean([1, 2, 3])
u = uuid.uuid4()
""", monkeypatch)
    assert env["mean_val"] == 2


def test_stdlib_modules_still_take_precedence_over_pure_overlay(monkeypatch):
    # el/stdlib/math.py exists (real Python-backed), so importing math by
    # default must still resolve there, not to el/pure_stdlib/math.el.
    env = run("""
import math
r = math.isqrt(10)
""", monkeypatch)
    assert env["r"] == 3
