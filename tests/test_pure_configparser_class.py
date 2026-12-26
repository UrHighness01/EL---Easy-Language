"""Tests for the pure EL configparser.ConfigParser class (pure_stdlib/
configparser.el).

Regression test: configparser.ConfigParser (real Python's OOP API) wasn't
implemented at all - "Attribute 'ConfigParser' not found" - only the
module's own simpler functional API (parse()/get()/set()/sections()) was.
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


def test_read_string_and_sections(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string('''
[section1]
key1 = value1
key2 = 42

[section2]
key3 = value3
''')
s = cfg.sections()
v = cfg["section1"]["key1"]
""", monkeypatch)
    assert env["s"] == ["section1", "section2"]
    assert env["v"] == "value1"


def test_values_stay_strings_unless_explicitly_converted(monkeypatch):
    # Real Python's configparser keeps every value as a plain str - only
    # getint()/getfloat()/getboolean() convert on demand.
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[s]\\nn = 42")
raw = cfg.get("s", "n")
as_int = cfg.getint("s", "n")
""", monkeypatch)
    assert env["raw"] == "42"
    assert env["as_int"] == 42


def test_getboolean(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[s]\\nflag = yes\\nflag2 = 0")
r1 = cfg.getboolean("s", "flag")
r2 = cfg.getboolean("s", "flag2")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False


def test_get_with_fallback_and_missing_raises(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[s]\\nk = v")
fallback_val = cfg.get("s", "missing", fallback="default")
caught = null
try:
    cfg.get("s", "missing")
except KeyError as e:
    caught = str(e)
""", monkeypatch)
    assert env["fallback_val"] == "default"
    # str(KeyError("missing")) is "'missing'" (repr'd), matching real
    # Python's own KeyError str() behavior.
    assert env["caught"] == "'missing'"


def test_has_section_has_option_add_section_set(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[s]\\nk = v")
has_s = cfg.has_section("s")
has_missing = cfg.has_section("missing")
has_opt = cfg.has_option("s", "k")
cfg.add_section("new")
cfg.set("new", "x", "1")
new_val = cfg["new"]["x"]
""", monkeypatch)
    assert env["has_s"] is True
    assert env["has_missing"] is False
    assert env["has_opt"] is True
    assert env["new_val"] == "1"
