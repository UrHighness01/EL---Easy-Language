"""Tests for pure EL TOML module (toml.el) — loads/dumps."""
from __future__ import annotations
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


def test_loads_string_key(monkeypatch):
    env = run("""
import toml
data = toml.loads("name = \\"Alice\\"")
v = data["name"]
""", monkeypatch)
    assert env["v"] == "Alice"


def test_loads_integer(monkeypatch):
    env = run("""
import toml
data = toml.loads("age = 30")
v = data["age"]
""", monkeypatch)
    assert env["v"] == 30


def test_loads_boolean(monkeypatch):
    env = run("""
import toml
data = toml.loads("active = true")
v = data["active"]
""", monkeypatch)
    assert env["v"] is True


def test_loads_float(monkeypatch):
    env = run("""
import toml
data = toml.loads("pi = 3.14")
v = data["pi"]
""", monkeypatch)
    assert abs(env["v"] - 3.14) < 0.001


def test_loads_array(monkeypatch):
    env = run("""
import toml
data = toml.loads("nums = [1, 2, 3]")
v = data["nums"]
""", monkeypatch)
    assert env["v"] == [1, 2, 3]


def test_dumps_roundtrip(monkeypatch):
    env = run("""
import toml
data = toml.loads("x = 42")
s = toml.dumps(data)
data2 = toml.loads(s)
v = data2["x"]
""", monkeypatch)
    assert env["v"] == 42


def test_dumps_escapes_embedded_quote_and_backslash(monkeypatch):
    # dumps_value() for str used to interpolate the raw string between
    # quotes with no escaping, so a value containing a literal '"' or '\'
    # produced TOML that loads() back as something different (or mis-parses
    # the next line) - the same escape-on-write bug family as ini_parser's
    # stringify().
    env = run("""
import toml
data = {}
data["name"] = "a\\"b\\\\c"
s = toml.dumps(data)
data2 = toml.loads(s)
v = data2["name"]
""", monkeypatch)
    assert env["v"] == 'a"b\\c'


def test_dumps_escapes_newline_in_string(monkeypatch):
    env = run("""
import toml
nl = chr(10)
data = {}
data["msg"] = "line1" + nl + "line2"
s = toml.dumps(data)
data2 = toml.loads(s)
v = data2["msg"]
""", monkeypatch)
    assert env["v"] == "line1\nline2"


def test_loads_dotted_table_header_creates_nested_tables(monkeypatch):
    # [a.b] is a dotted table header per the TOML spec, meaning a nested
    # table "b" inside table "a" - loads() used to treat "a.b" as a
    # single flat key instead of navigating/creating the nested chain.
    env = run("""
import toml
nl = chr(10)
text = "[a.b]" + nl + "x = 1"
data = toml.loads(text)
a = data["a"]
b = a["b"]
v = b["x"]
""", monkeypatch)
    assert env["v"] == 1


def test_loads_multi_level_dotted_table_header(monkeypatch):
    env = run("""
import toml
nl = chr(10)
text = "[server]" + nl + "host = \\"localhost\\"" + nl + nl + "[server.db]" + nl + "port = 5432"
data = toml.loads(text)
server = data["server"]
host = server["host"]
db = server["db"]
port = db["port"]
""", monkeypatch)
    assert env["host"] == "localhost"
    assert env["port"] == 5432
