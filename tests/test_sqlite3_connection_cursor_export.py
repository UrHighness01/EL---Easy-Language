"""
Regression test: sqlite3.Connection and sqlite3.Cursor were not exported from
the FFI el/stdlib/sqlite3.py module, so referencing them (e.g. for isinstance
checks) raised an uncatchable internal RuntimeErrorEL ("Attribute 'Connection'
not found") instead of resolving to the real classes, unlike CPython.
"""
import os
import textwrap

import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_ffi_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "0"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_sqlite3_connection_and_cursor_are_exported_without_crashing():
    interp = run(textwrap.dedent("""
    import sqlite3
    conn = sqlite3.connect(":memory:")
    cls_names = [sqlite3.Connection.__name__, sqlite3.Cursor.__name__]
    """))
    assert interp.env.get('cls_names') == ['Connection', 'Cursor']


def test_sqlite3_cursor_isinstance():
    interp = run(textwrap.dedent("""
    import sqlite3
    conn = sqlite3.connect(":memory:")
    cur = conn.cursor()
    result = isinstance(cur, sqlite3.Cursor)
    """))
    assert interp.env.get('result') is True
