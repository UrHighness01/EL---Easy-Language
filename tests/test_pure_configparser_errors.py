"""Regression test: configparser.el lacked DEFAULTSECT and the
NoSectionError/NoOptionError/DuplicateSectionError exception aliases -
ConfigParser.get() raised a bare KeyError regardless of whether the
section or the option was missing, and add_section() silently
overwrote an existing section instead of raising."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_defaultsect_constant(monkeypatch):
    env = run("""
import configparser
r = configparser.DEFAULTSECT
""", monkeypatch)
    assert env["r"] == "DEFAULT"


def test_no_section_error(monkeypatch):
    env = run("""
import configparser
cp = configparser.ConfigParser()
cp.read_string("[sec]\\nkey=val\\n")
caught = false
try:
    cp.get("nope", "key")
except configparser.NoSectionError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_no_option_error(monkeypatch):
    env = run("""
import configparser
cp = configparser.ConfigParser()
cp.read_string("[sec]\\nkey=val\\n")
caught = false
try:
    cp.get("sec", "missing")
except configparser.NoOptionError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_duplicate_section_error(monkeypatch):
    env = run("""
import configparser
cp = configparser.ConfigParser()
cp.add_section("sec")
caught = false
try:
    cp.add_section("sec")
except configparser.DuplicateSectionError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True
