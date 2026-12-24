"""Tests for the zipfile and tarfile stdlib modules.

Regression coverage:
- Neither module existed at all before.
- A context manager returned from a *function* call (e.g.
  tarfile.open(), which goes through the FFI's PythonMethod wrapper for
  its __exit__, unlike a raw class like zipfile.ZipFile called directly)
  crashed with "missing 2 required positional arguments" - the earlier
  fix for raw-callable __exit__ methods didn't cover the PythonMethod
  wrapping path at all.
"""
from __future__ import annotations
import os
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_zipfile_write_and_read(tmp_path=None):
    path = os.path.join(tempfile.gettempdir(), "el_test_zipfile_regression.zip")
    try:
        env = run(f"""
import zipfile
with zipfile.ZipFile({path!r}, "w") as zf:
    zf.writestr("hello.txt", "hello world")

with zipfile.ZipFile({path!r}, "r") as zf:
    names = zf.namelist()
    content = zf.read("hello.txt")
""")
        assert env["names"] == ["hello.txt"]
        assert env["content"] == b"hello world"
    finally:
        if os.path.exists(path):
            os.remove(path)


def test_tarfile_open_as_context_manager():
    # Regression test: tarfile.open() returns its TarFile through a
    # regular FFI function call (wrapped as PythonObject/PythonMethod),
    # unlike zipfile.ZipFile() which is called directly as a raw class -
    # exercising the PythonMethod branch of the with-statement's
    # 3-arg-__exit__ detection specifically.
    path = os.path.join(tempfile.gettempdir(), "el_test_tarfile_regression.tar")
    try:
        env = run(f"""
import tarfile
with tarfile.open({path!r}, "w") as tf:
    pass
ok = tarfile.is_tarfile({path!r})
""")
        assert env["ok"] is True
    finally:
        if os.path.exists(path):
            os.remove(path)
