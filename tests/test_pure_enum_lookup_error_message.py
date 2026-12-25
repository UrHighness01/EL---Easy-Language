"""Regression test: EnumClass(value) with no matching member raised
ValueError(str(value) + " is not a valid " + name) instead of real
Python's ValueError(repr(value) + " is not a valid " + name) - a
string value's error was missing its quotes ("unknown is not a valid
Status" vs real Python's "'unknown' is not a valid Status").
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_enum_lookup_error_quotes_string_value(monkeypatch):
    env = run("""
from enum import Enum
class Status(Enum):
    ACTIVE = "active"

caught = null
try:
    Status("unknown")
except ValueError as e:
    caught = str(e)
""", monkeypatch)
    assert env["caught"] == "'unknown' is not a valid Status"


def test_enum_lookup_error_int_value_unquoted(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1

caught = null
try:
    Color(99)
except ValueError as e:
    caught = str(e)
""", monkeypatch)
    assert env["caught"] == "99 is not a valid Color"
