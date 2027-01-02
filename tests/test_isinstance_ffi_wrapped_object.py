"""Regression test: isinstance() on an FFI-wrapped real Python object
(el.ffi.PythonObject, e.g. ast.parse()'s return value) against a real
Python type always returned False, even for an exact match - the final
generic fallback in _el_isinstance_check called `isinstance(obj, cls)`
on the wrapper itself rather than the real object it carries on
`.py_obj`, and PythonObject is never a subclass of whatever type it
wraps.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_isinstance_matches_ffi_wrapped_ast_node(monkeypatch):
    env = run("""
import ast
tree = ast.parse("x = 1 + 2")
r = isinstance(tree, ast.Module)
""", monkeypatch)
    assert env["r"] is True


def test_isinstance_rejects_wrong_ffi_wrapped_type(monkeypatch):
    env = run("""
import ast
tree = ast.parse("x = 1 + 2")
r = isinstance(tree, ast.Expr)
""", monkeypatch)
    assert env["r"] is False


def test_isinstance_matches_ffi_wrapped_object_against_tuple(monkeypatch):
    env = run("""
import ast
tree = ast.parse("x = 1 + 2")
r = isinstance(tree, (ast.Expr, ast.Module))
""", monkeypatch)
    assert env["r"] is True


def test_type_of_ffi_wrapped_object_returns_real_type_not_wrapper_name(monkeypatch):
    # type(x) on an FFI-wrapped real Python object previously returned
    # the literal string 'PythonObject' (leaking the internal wrapper
    # class name) instead of the real type (e.g. ast.Module).
    env = run("""
import ast
tree = ast.parse("x = 1 + 2")
r = [type(tree) is ast.Module, type(tree).__name__, type(tree) is ast.Expr]
""", monkeypatch)
    assert env["r"] == [True, "Module", False]
