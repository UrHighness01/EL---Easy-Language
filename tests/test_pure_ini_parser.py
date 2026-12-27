"""Tests for pure EL ini_parser module (pure_stdlib/ini_parser.el).

Uses chr(10) for newlines since EL strings can't contain literal newlines.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def run_ini(code: str, monkeypatch):
    return run(code, monkeypatch)


# ── Basic parsing ─────────────────────────────────────────────────────────────

def test_parse_empty(monkeypatch):
    env = run_ini("import ini_parser\nc = ini_parser.parse(\"\")\nk = keys(c)\ncount = len(k)", monkeypatch)
    assert env["count"] == 0


def test_parse_single_key(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[server]" + nl + "host=localhost" + nl + "port=8080"
c = ini_parser.parse(text)
host = c["server"]["host"]
port = c["server"]["port"]
""", monkeypatch)
    assert env["host"] == "localhost"
    assert env["port"] == 8080


def test_parse_two_sections(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[db]" + nl + "user=admin" + nl + "[app]" + nl + "name=myapp"
c = ini_parser.parse(text)
user = c["db"]["user"]
name = c["app"]["name"]
""", monkeypatch)
    assert env["user"] == "admin"
    assert env["name"] == "myapp"


def test_parse_int(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "count=42"
c = ini_parser.parse(text)
v = c["x"]["count"]
""", monkeypatch)
    assert env["v"] == 42


def test_parse_negative_int(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "delta=-7"
c = ini_parser.parse(text)
v = c["x"]["delta"]
""", monkeypatch)
    assert env["v"] == -7
    assert type(env["v"]) is int


def test_parse_negative_float(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "delta=-3.5"
c = ini_parser.parse(text)
v = c["x"]["delta"]
""", monkeypatch)
    assert env["v"] == -3.5


def test_parse_bool_true(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "enabled=true"
c = ini_parser.parse(text)
v = c["x"]["enabled"]
""", monkeypatch)
    assert env["v"] is True


def test_parse_bool_false(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "enabled=false"
c = ini_parser.parse(text)
v = c["x"]["enabled"]
""", monkeypatch)
    assert env["v"] is False


def test_parse_comment_hash(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "key=val # comment"
c = ini_parser.parse(text)
v = c["x"]["key"]
""", monkeypatch)
    assert env["v"] == "val"


def test_parse_comment_semicolon(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "key=val ; comment"
c = ini_parser.parse(text)
v = c["x"]["key"]
""", monkeypatch)
    assert env["v"] == "val"


# ── get / set ─────────────────────────────────────────────────────────────────

def test_get_existing(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[s]" + nl + "k=v"
c = ini_parser.parse(text)
v = ini_parser.get(c, "s", "k", "def")
""", monkeypatch)
    assert env["v"] == "v"


def test_get_default(monkeypatch):
    env = run_ini("""
import ini_parser
c = {}
c["s"] = {"k": "v"}
v = ini_parser.get(c, "s", "missing", "fallback")
""", monkeypatch)
    assert env["v"] == "fallback"


def test_set(monkeypatch):
    env = run_ini("""
import ini_parser
c = {}
ini_parser.set(c, "sec", "key", "val")
v = c["sec"]["key"]
""", monkeypatch)
    assert env["v"] == "val"


# ── has_section / has_option ──────────────────────────────────────────────────

def test_has_section_true(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "a=1"
c = ini_parser.parse(text)
h = ini_parser.has_section(c, "x")
""", monkeypatch)
    assert env["h"] is True


def test_has_section_false(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "a=1"
c = ini_parser.parse(text)
h = ini_parser.has_section(c, "y")
""", monkeypatch)
    assert env["h"] is False


def test_has_option(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "a=1"
c = ini_parser.parse(text)
h = ini_parser.has_option(c, "x", "a")
""", monkeypatch)
    assert env["h"] is True


# ── sections / options ────────────────────────────────────────────────────────

def test_sections(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[a]" + nl + "k=v" + nl + "[b]" + nl + "k=v"
c = ini_parser.parse(text)
s = ini_parser.sections(c)
count = len(s)
""", monkeypatch)
    assert env["count"] == 2


def test_options(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[x]" + nl + "a=1" + nl + "b=2"
c = ini_parser.parse(text)
o = ini_parser.options(c, "x")
count = len(o)
""", monkeypatch)
    assert env["count"] == 2


# ── stringify round-trip ──────────────────────────────────────────────────────

def test_stringify_roundtrip(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[s]" + nl + "k=v" + nl + "[other]" + nl + "x=42"
c1 = ini_parser.parse(text)
s = ini_parser.stringify(c1)
c2 = ini_parser.parse(s)
v = c2["s"]["k"]
num = c2["other"]["x"]
""", monkeypatch)
    assert env["v"] == "v"
    assert env["num"] == 42


def test_stringify_roundtrip_value_with_hash(monkeypatch):
    env = run_ini("""
import ini_parser
c = {}
ini_parser.set(c, "sec", "note", "hello # world")
s = ini_parser.stringify(c)
c2 = ini_parser.parse(s)
v = c2["sec"]["note"]
""", monkeypatch)
    assert env["v"] == "hello # world"


def test_stringify_roundtrip_value_with_semicolon(monkeypatch):
    env = run_ini("""
import ini_parser
c = {}
ini_parser.set(c, "sec", "note", "a;b;c")
s = ini_parser.stringify(c)
c2 = ini_parser.parse(s)
v = c2["sec"]["note"]
""", monkeypatch)
    assert env["v"] == "a;b;c"


# ── remove_section / remove_option ────────────────────────────────────────────

def test_remove_section(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[a]" + nl + "k=v" + nl + "[b]" + nl + "k=v"
c = ini_parser.parse(text)
c2 = ini_parser.remove_section(c, "a")
h = ini_parser.has_section(c2, "a")
""", monkeypatch)
    assert env["h"] is False


def test_remove_option(monkeypatch):
    env = run_ini("""
import ini_parser
nl = chr(10)
text = "[a]" + nl + "x=1" + nl + "y=2"
c = ini_parser.parse(text)
c2 = ini_parser.remove_option(c, "a", "x")
h = ini_parser.has_option(c2, "a", "x")
""", monkeypatch)
    assert env["h"] is False
