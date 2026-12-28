"""Regression test: stat module (os.stat()/os.lstat() mode helpers)
had no implementation at all - neither pure nor FFI."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure):
    monkeypatch.setenv("EL_PURE_STDLIB", "1" if pure else "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_s_isdir_on_real_directory_pure(monkeypatch):
    env = run("""
import stat
import os
mode = os.stat(".").st_mode
r = stat.S_ISDIR(mode)
""", monkeypatch, True)
    assert env["r"] is True


def test_s_isdir_on_real_directory_ffi(monkeypatch):
    env = run("""
import stat
import os
mode = os.stat(".").st_mode
r = stat.S_ISDIR(mode)
""", monkeypatch, False)
    assert env["r"] is True


def test_s_isreg_false_for_directory(monkeypatch):
    env = run("""
import stat
import os
mode = os.stat(".").st_mode
r = stat.S_ISREG(mode)
""", monkeypatch, True)
    assert env["r"] is False


def test_filemode_directory(monkeypatch):
    env = run("""
import stat
import os
mode = os.stat(".").st_mode
r = stat.filemode(mode)
""", monkeypatch, True)
    assert env["r"][0] == "d"


def test_mode_constants(monkeypatch):
    env = run("""
import stat
r1 = stat.S_IFREG
r2 = stat.S_ISREG(stat.S_IFREG)
r3 = stat.S_IRUSR
""", monkeypatch, True)
    assert env["r1"] == 0o100000
    assert env["r2"] is True
    assert env["r3"] == 0o400


def test_filemode_unknown_filetype_pure(monkeypatch):
    # CPython's stat.filemode() reports an unrecognized file type (no
    # S_IFMT bits set) with "?" as the first character, not "-".
    env = run("""
import stat
zero = stat.filemode(0)
perms_only = stat.filemode(0o644)
""", monkeypatch, True)
    assert env["zero"] == "?---------"
    assert env["perms_only"] == "?rw-r--r--"


def test_filemode_unknown_filetype_ffi(monkeypatch):
    env = run("""
import stat
zero = stat.filemode(0)
""", monkeypatch, False)
    assert env["zero"] == "?---------"
