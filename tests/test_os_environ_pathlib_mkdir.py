"""Regression tests for two gaps found while probing os/pathlib:

1. os.environ was missing entirely ("Attribute 'environ' not found").

2. pathlib.Path.mkdir() only ever accepted a `mode` argument - calling
   it with `exist_ok=`/`parents=` (its two most commonly used
   keywords) raised "Unexpected keyword args: exist_ok".
"""
from __future__ import annotations
import os
import shutil
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_os_environ_get_and_set(monkeypatch):
    env = run("""
import os
os.environ["EL_PROBE_TEST_VAR"] = "hello"
r_get = os.environ.get("EL_PROBE_TEST_VAR")
r_getenv = os.getenv("EL_PROBE_TEST_VAR")
""", monkeypatch)
    assert env["r_get"] == "hello"
    assert env["r_getenv"] == "hello"
    os.environ.pop("EL_PROBE_TEST_VAR", None)


def test_pathlib_mkdir_exist_ok(monkeypatch, tmp_path):
    target = tmp_path / "probe_dir"
    code = f"""
import pathlib
p = pathlib.Path({str(target)!r})
p.mkdir()
p.mkdir(exist_ok=true)
r_exists = p.exists()
"""
    env = run(code, monkeypatch)
    assert env["r_exists"] is True


def test_pathlib_mkdir_without_exist_ok_raises(monkeypatch, tmp_path):
    target = tmp_path / "probe_dir2"
    target.mkdir()
    code = f"""
import pathlib
p = pathlib.Path({str(target)!r})
caught = false
try:
    p.mkdir()
except FileExistsError:
    caught = true
"""
    env = run(code, monkeypatch)
    assert env["caught"] is True


def test_pathlib_mkdir_parents(monkeypatch, tmp_path):
    target = tmp_path / "a" / "b" / "c"
    code = f"""
import pathlib
p = pathlib.Path({str(target)!r})
p.mkdir(parents=true, exist_ok=true)
r_exists = p.exists()
"""
    env = run(code, monkeypatch)
    assert env["r_exists"] is True
