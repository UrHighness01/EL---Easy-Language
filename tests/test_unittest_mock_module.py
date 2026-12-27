"""Regression test: unittest.mock was an entirely unreachable dotted
submodule - `import unittest.mock` failed with "Module 'unittest.mock'
not found", even though the parent `unittest` module (its own
different, pure-EL implementation) "existed". Mirrors the dynamic
re-export pattern already used for ast.py/token.py/urllib/request.py.

Calling a Mock/MagicMock instance and then reading .called/.call_count
previously returned stale/wrong values - traced to a separate bug in
el/interpreter.py's attribute-access dispatch (the `_python_type`
builtin-type-wrapper shortcut did `getattr(left_val, '_python_type',
None)`, and Mock's permissive __getattr__ never raises AttributeError,
so it returned a bogus auto-created child Mock instead of None,
hijacking the lookup through that child's own same-named attribute).
Fixed by requiring `isinstance(python_type, type)`, not just
`is not None`; see test_called_and_call_count_tracked below.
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


def test_called_and_call_count_tracked(monkeypatch):
    env = run("""
import unittest.mock
m = unittest.mock.Mock()
before = m.called
m()
after_one = m.called
count_one = m.call_count
m(1, 2, key="val")
count_two = m.call_count
""", monkeypatch)
    assert env["before"] is False
    assert env["after_one"] is True
    assert env["count_one"] == 1
    assert env["count_two"] == 2
