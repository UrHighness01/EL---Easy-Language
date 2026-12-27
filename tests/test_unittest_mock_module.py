"""Regression test: unittest.mock was an entirely unreachable dotted
submodule - `import unittest.mock` failed with "Module 'unittest.mock'
not found", even though the parent `unittest` module (its own
different, pure-EL implementation) "existed". Mirrors the dynamic
re-export pattern already used for ast.py/token.py/urllib/request.py.

Note: calling a Mock/MagicMock instance through EL's FFI calling
convention does not register .called/.call_count (a deeper FFI
calling-convention gap, out of scope here) - these tests only cover
what genuinely works: construction, configured return_value, and
attribute/class presence.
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


def test_mock_return_value(monkeypatch):
    env = run("""
import unittest.mock
m = unittest.mock.Mock(return_value=42)
r = m()
""", monkeypatch)
    assert env["r"] == 42


def test_magicmock_return_value(monkeypatch):
    env = run("""
import unittest.mock
m = unittest.mock.MagicMock(return_value="x")
r = m()
""", monkeypatch)
    assert env["r"] == "x"


def test_mock_classes_present(monkeypatch):
    env = run("""
import unittest.mock
r1 = hasattr(unittest.mock, "patch")
r2 = hasattr(unittest.mock, "call")
r3 = hasattr(unittest.mock, "MagicMock")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is True
    assert env["r3"] is True
