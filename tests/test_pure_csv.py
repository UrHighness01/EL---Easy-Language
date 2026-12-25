"""Tests for pure EL CSV module (csv.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_reader_simple(monkeypatch):
    env = run("""
import csv
text = 'a,b,c'
rows = csv.reader(text, ',')
first = rows[0]
""", monkeypatch)
    assert env["first"] == ["a", "b", "c"]


def test_reader_multirow(monkeypatch):
    env = run("""
import csv
nl = chr(10)
text = 'a,b,c' + nl + '1,2,3'
rows = csv.reader(text, ',')
count = len(rows)
header = rows[0]
data = rows[1]
""", monkeypatch)
    assert env["count"] == 2
    assert env["header"] == ["a", "b", "c"]
    assert env["data"] == ["1", "2", "3"]


def test_reader_custom_delimiter(monkeypatch):
    env = run("""
import csv
text = 'a;b;c'
rows = csv.reader(text, ';')
first = rows[0]
""", monkeypatch)
    assert env["first"] == ["a", "b", "c"]


def test_writer_basic(monkeypatch):
    env = run("""
import csv
rows = [['name', 'age'], ['Alice', '30'], ['Bob', '25']]
text = csv.writer(rows, ',')
""", monkeypatch)
    lines = env["text"].strip().split("\n")
    assert len(lines) == 3
    assert "name" in lines[0]
    assert "Alice" in lines[1]


def test_reader_quoted_field(monkeypatch):
    env = run("""
import csv
text = '"hello, world",42'
rows = csv.reader(text, ',')
first = rows[0]
f0 = first[0]
f1 = first[1]
""", monkeypatch)
    assert env["f0"] == "hello, world"
    assert env["f1"] == "42"


def test_count_columns(monkeypatch):
    env = run("""
import csv
text = 'a,b,c,d'
n = csv.count_columns(text, ',')
""", monkeypatch)
    assert env["n"] == 4


def test_count_rows(monkeypatch):
    env = run("""
import csv
nl = chr(10)
text = 'a,b' + nl + 'c,d' + nl + 'e,f'
n = csv.count_rows(text, ',')
""", monkeypatch)
    assert env["n"] == 3


def test_get_column(monkeypatch):
    env = run("""
import csv
nl = chr(10)
text = 'a,b,c' + nl + '1,2,3' + nl + '4,5,6'
col = csv.get_column(text, 1, ',')
""", monkeypatch)
    assert env["col"] == ["b", "2", "5"]


def test_reader_quoted_field_with_embedded_newline(monkeypatch):
    # RFC 4180 allows a quoted field to contain a literal newline.
    # reader() used to pre-split the text into lines with splitlines()
    # before parsing quotes, so such a field got cut in half and the row
    # was corrupted into two rows instead of staying one field.
    env = run("""
import csv
nl = chr(10)
text = '"multi' + nl + 'line",b' + nl + 'x,y'
rows = csv.reader(text, ',')
r0 = rows[0]
r1 = rows[1]
""", monkeypatch)
    assert env["r0"] == ["multi\nline", "b"]
    assert env["r1"] == ["x", "y"]


def test_reader_defaults_delimiter_to_comma(monkeypatch):
    # reader()'s delimiter parameter had no default, unlike real
    # Python's csv.reader(f, delimiter=',') - csv.reader(text) alone
    # (the common case) raised "Missing required argument 'delimiter'"
    # instead of defaulting to a comma.
    env = run("""
import csv
text = 'a,b,c'
rows = csv.reader(text)
first = rows[0]
""", monkeypatch)
    assert env["first"] == ["a", "b", "c"]


def test_writer_and_helpers_default_delimiter_to_comma(monkeypatch):
    # Same missing-default bug as reader(), affecting every other
    # csv.el function taking a delimiter parameter.
    env = run("""
import csv
w = csv.writer([["a", "b"], ["1", "2"]])
cols = csv.count_columns("a,b,c")
rows_n = csv.count_rows("a\\nb\\nc")
col0 = csv.get_column("a,b\\n1,2", 0)
col_by_name = csv.get_column_by_name("a,b\\n1,2", "a")
dict_rows = csv.DictReader("a,b\\n1,2\\n")
dict_w = csv.DictWriter([{"a": "1", "b": "2"}], ["a", "b"])
""", monkeypatch)
    assert env["w"] == "a,b\n1,2"
    assert env["cols"] == 3
    assert env["rows_n"] == 3
    assert env["col0"] == ["a", "1"]
    assert env["col_by_name"] == ["1"]
    assert env["dict_rows"] == [{"a": "1", "b": "2"}]
    assert env["dict_w"] == "a,b\n1,2"
