"""Regression test: the zipfile FFI wrapper was missing ZipInfo, Path,
LargeZipFile, and the legacy BadZipfile alias."""
from __future__ import annotations
import os
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_zipinfo_and_path(tmp_path):
    zip_path = str(tmp_path / "test.zip")
    env = run(f"""
import zipfile

with zipfile.ZipFile({zip_path!r}, "w") as zf:
    zf.writestr("hello.txt", "hello world")

info = zipfile.ZipInfo("foo.txt")
r1 = info.filename

zp = zipfile.Path({zip_path!r}, "hello.txt")
r2 = zp.read_text()

r3 = zipfile.LargeZipFile is not null
r4 = zipfile.BadZipfile is zipfile.BadZipFile
""")
    assert env["r1"] == "foo.txt"
    assert env["r2"] == "hello world"
    assert env["r3"] is True
    assert env["r4"] is True
