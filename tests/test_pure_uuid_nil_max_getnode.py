"""Regression test: uuid.el lacked NIL/MAX constants and getnode()."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_nil_and_max(monkeypatch):
    env = run("""
import uuid
r1 = str(uuid.NIL)
r2 = str(uuid.MAX)
""", monkeypatch)
    assert env["r1"] == "00000000-0000-0000-0000-000000000000"
    assert env["r2"] == "ffffffff-ffff-ffff-ffff-ffffffffffff"


def test_getnode_stable_and_positive(monkeypatch):
    env = run("""
import uuid
n1 = uuid.getnode()
n2 = uuid.getnode()
r = n1 > 0 and n1 == n2
""", monkeypatch)
    assert env["r"] is True


def test_uuid_ordering_comparisons(monkeypatch):
    # Real Python's uuid.UUID supports <, <=, >, >= (ordered by .int).
    # The EL pure UUID class only defined __eq__/__hash__, so any
    # ordering comparison between two UUID instances raised a
    # TypeError ("'<' not supported between instances of 'UUID' and
    # 'UUID'") instead of comparing.
    env = run("""
import uuid
lo = uuid.UUID(uuid.NIL)
hi = uuid.UUID(uuid.MAX)
r_lt = lo < hi
r_gt = hi > lo
r_le1 = lo <= lo
r_le2 = lo <= hi
r_ge1 = hi >= hi
r_ge2 = hi >= lo
r_not_lt = hi < lo
""", monkeypatch)
    assert env["r_lt"] is True
    assert env["r_gt"] is True
    assert env["r_le1"] is True
    assert env["r_le2"] is True
    assert env["r_ge1"] is True
    assert env["r_ge2"] is True
    assert env["r_not_lt"] is False
