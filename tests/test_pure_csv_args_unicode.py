"""Tests for csv_utils, args, unicode modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_csv_parse(monkeypatch):
    env = run("""import csv_utils
nl = chr(10)
r = csv_utils.parse("a,b" + nl + "1,2")
c = len(r)
""", monkeypatch)
    assert env["c"] == 2

def test_csv_parse_line(monkeypatch):
    env = run("import csv_utils\nr = csv_utils.parse_line(\"x,y,z\")", monkeypatch)
    assert len(env["r"]) == 3

def test_csv_format_row(monkeypatch):
    env = run("import csv_utils\nr = csv_utils.format_row([\"a\", \"b\"])", monkeypatch)
    assert env["r"] == "a,b"

def test_args_parse_flag(monkeypatch):
    env = run("""import args
s = {"--v": args.flag("verbose")}
r = args.parse(["--v"], s)
""", monkeypatch)
    assert "--v" in env["r"]

def test_args_positional(monkeypatch):
    env = run("""import args
r = args.parse(["file.txt", "--x"], {"--x": args.flag("x")})
p = r["_"]
c = len(p)
""", monkeypatch)
    assert env["c"] == 1

def test_unicode_is_ascii(monkeypatch):
    env = run("import unicode\nr = unicode.is_ascii(\"test\")", monkeypatch)
    assert env["r"] is True

def test_unicode_display_width(monkeypatch):
    env = run("import unicode\nr = unicode.display_width(\"ab\")", monkeypatch)
    assert env["r"] == 2

def test_timed_cache_put_get(monkeypatch):
    env = run("""import timed_cache
c = timed_cache.create(60)
timed_cache.put(c, "k", 99)
v = timed_cache.get(c, "k")
""", monkeypatch)
    assert env["v"] == 99

def test_timed_cache_has_with_null_value(monkeypatch):
    # has() must report an explicitly-cached null value as present,
    # not confuse it with the "not found" sentinel.
    env = run("""import timed_cache
c = timed_cache.create(60)
timed_cache.put(c, "k", null)
h = timed_cache.has(c, "k")
missing = timed_cache.has(c, "nope")
""", monkeypatch)
    assert env["h"] is True
    assert env["missing"] is False
