"""Regression tests for pathlib.Path gaps found while probing:

1. touch() and unlink() weren't implemented at all ("Attribute
   'touch'/'unlink' not found").

2. glob(pattern) ignored its pattern argument entirely and returned
   every entry in the directory regardless of match.

3. rglob() (recursive glob) wasn't implemented at all.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_touch_and_unlink(monkeypatch, tmp_path):
    target = tmp_path / "probe.txt"
    code = f"""
import pathlib
p = pathlib.Path({str(target)!r})
p.touch()
r_exists_after_touch = p.exists()
p.unlink()
r_exists_after_unlink = p.exists()
"""
    env = run(code, monkeypatch)
    assert env["r_exists_after_touch"] is True
    assert env["r_exists_after_unlink"] is False


def test_unlink_missing_ok(monkeypatch, tmp_path):
    target = tmp_path / "does_not_exist.txt"
    code = f"""
import pathlib
p = pathlib.Path({str(target)!r})
caught = false
try:
    p.unlink()
except FileNotFoundError:
    caught = true
p.unlink(missing_ok=true)
no_crash = true
"""
    env = run(code, monkeypatch)
    assert env["caught"] is True
    assert env["no_crash"] is True


def test_glob_filters_by_pattern(monkeypatch, tmp_path):
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "b.md").write_text("y")
    code = f"""
import pathlib
p = pathlib.Path({str(tmp_path)!r})
r = sorted([x.name for x in p.glob("*.txt")])
"""
    env = run(code, monkeypatch)
    assert env["r"] == ["a.txt"]


def test_rglob_recurses_into_subdirectories(monkeypatch, tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "a.txt").write_text("x")
    (tmp_path / "sub" / "b.txt").write_text("y")
    (tmp_path / "sub" / "c.md").write_text("z")
    code = f"""
import pathlib
p = pathlib.Path({str(tmp_path)!r})
r = sorted([x.name for x in p.rglob("*.txt")])
"""
    env = run(code, monkeypatch)
    assert env["r"] == ["a.txt", "b.txt"]
