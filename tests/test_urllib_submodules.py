"""Regression test: urllib.request/urllib.error/urllib.robotparser were
entirely unreachable as dotted submodules even though el/stdlib/urllib.py
(a flat custom module) imported real urllib.request/urllib.error
internally - `import urllib.request` from EL code failed outright."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_urllib_request_build():
    env = run("""
import urllib.request
req = urllib.request.Request("https://example.com")
r = req.full_url
""")
    assert env["r"] == "https://example.com"


def test_urllib_error_catchable():
    env = run("""
import urllib.error
caught = false
try:
    raise urllib.error.URLError("boom")
except urllib.error.URLError as e:
    caught = true
r = caught
""")
    assert env["r"] is True


def test_urllib_robotparser_class_exists():
    env = run("""
import urllib.robotparser
rp = urllib.robotparser.RobotFileParser()
r = type(rp).__name__
""")
    assert env["r"] == "RobotFileParser"
