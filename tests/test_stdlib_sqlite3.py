"""Tests for the sqlite3 stdlib module (el/stdlib/sqlite3.py).

Regression coverage: the sqlite3 module didn't exist at all - 'import
sqlite3' always failed.
"""
from __future__ import annotations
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


def test_connect_create_insert_select():
    env = run("""
import sqlite3
conn = sqlite3.connect(":memory:")
cur = conn.cursor()
cur.execute("CREATE TABLE t (x INTEGER)")
cur.execute("INSERT INTO t VALUES (?)", (42,))
conn.commit()
cur.execute("SELECT x FROM t")
rows = cur.fetchall()
"""
    )
    assert list(env["rows"][0]) == [42]


def test_integrity_error_exposed():
    env = run("""
import sqlite3
is_exc_class = issubclass(sqlite3.IntegrityError, sqlite3.Error)
""")
    assert env["is_exc_class"] is True
