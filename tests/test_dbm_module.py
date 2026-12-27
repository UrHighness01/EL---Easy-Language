"""Regression test: dbm module had no implementation at all."""
from __future__ import annotations
import tempfile
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_dbm_open_set_get_roundtrip(tmp_path):
    path = str(tmp_path / "testdb")
    env = run(f"""
import dbm
db = dbm.open({path!r}, "c")
db["foo"] = "bar"
r = db["foo"]
db.close()
""")
    assert env["r"] == b"bar"


def test_dbm_error_and_whichdb(tmp_path):
    path = str(tmp_path / "testdb2")
    env = run(f"""
import dbm
db = dbm.open({path!r}, "c")
db["x"] = "1"
db.close()
kind = dbm.whichdb({path!r})
err = dbm.error
""")
    assert env["kind"] is not None
    assert env["err"] is not None
