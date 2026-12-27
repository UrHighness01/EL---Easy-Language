"""Regression test: importlib (and its util/machinery/metadata
submodules) had no implementation at all - `import importlib` failed
with "Module 'importlib' not found"."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_import_module(monkeypatch):
    env = run("""
import importlib
mod = importlib.import_module("math")
r = mod.sqrt(4.0)
""", monkeypatch)
    assert env["r"] == 2.0


def test_importlib_util_find_spec(monkeypatch):
    env = run("""
import importlib.util
spec = importlib.util.find_spec("math")
r = spec is not null
""", monkeypatch)
    assert env["r"] is True


def test_importlib_machinery_source_file_loader_exists(monkeypatch):
    env = run("""
import importlib.machinery
r = importlib.machinery.SourceFileLoader
""", monkeypatch)
    assert env["r"] is not None


def test_importlib_metadata_version(monkeypatch):
    env = run("""
import importlib.metadata
r = hasattr(importlib.metadata, "version")
""", monkeypatch)
    assert env["r"] is True
