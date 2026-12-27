"""Regression test: xml.dom.minidom and xml.sax were unreachable
dotted submodules (xml.etree.ElementTree existed but these didn't),
same pattern as http.cookies/html.parser/urllib.request earlier."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_minidom_parse_string():
    env = run("""
import xml.dom.minidom
doc = xml.dom.minidom.parseString("<root><a>1</a></root>")
r = doc.documentElement.tagName
""")
    assert env["r"] == "root"


def test_sax_parse_string_with_default_handler():
    env = run("""
import xml.sax
h = xml.sax.ContentHandler()
xml.sax.parseString(b"<root><a>1</a></root>", h)
r = "done"
""")
    assert env["r"] == "done"


def test_sax_make_parser():
    env = run("""
import xml.sax
p = xml.sax.make_parser()
r = p is not null
""")
    assert env["r"] is True
