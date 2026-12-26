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


def test_row_factory_and_row_class_exposed():
    """sqlite3.Row didn't exist ("Attribute 'Row' not found"), and even
    after adding it, `con.row_factory = sqlite3.Row` silently failed:
    sqlite3.Connection is callable, so python_to_el wrapped it as a
    PythonFunction rather than PythonObject, and attribute assignment
    stored row_factory on the wrapper rather than the real connection -
    so fetchone() kept returning plain tuple rows (flattened to lists).
    hasattr()/getattr() on a PythonObject also always returned False
    because they went through plain getattr(), not .get_attr(), and
    dict(row) lacked Python's keys() mapping protocol."""
    env = run("""
import sqlite3
con = sqlite3.connect(":memory:")
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute("CREATE TABLE t (id INTEGER, name TEXT)")
cur.execute("INSERT INTO t VALUES (1, 'a')")
row = cur.execute("SELECT * FROM t").fetchone()
name_by_key = row["name"]
name_by_idx = row[0]
keys = list(row.keys())
has_keys = hasattr(row, "keys")
as_dict = dict(row)
con.close()
""")
    assert env["name_by_key"] == "a"
    assert env["name_by_idx"] == 1
    assert env["keys"] == ["id", "name"]
    assert env["has_keys"] is True
    assert env["as_dict"] == {"id": 1, "name": "a"}


def test_connection_as_context_manager():
    """`with con:` failed - sqlite3.Connection is callable (wrapped as
    PythonFunction), and the with-statement's __enter__/__exit__ call
    path called it as `fn(*args)` instead of EL's (interp, args)
    convention, raising "PythonFunction.__call__() missing 2 required
    positional arguments"."""
    env = run("""
import sqlite3
con = sqlite3.connect(":memory:")
with con:
    con.execute("CREATE TABLE t (x INTEGER)")
    con.execute("INSERT INTO t VALUES (7)")
val = con.execute("SELECT x FROM t").fetchone()[0]
caught = false
try:
    with con:
        raise ValueError("boom")
except ValueError:
    caught = true
con.close()
""")
    assert env["val"] == 7
    assert env["caught"] is True
