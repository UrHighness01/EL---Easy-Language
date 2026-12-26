"""Regression tests:
1. LookupError (the common base class of KeyError/IndexError in real
   Python) wasn't registered as a builtin exception name at all
   ("Undefined variable 'LookupError'").
2. contextvars wasn't implemented at all ("Module 'contextvars' not
   found").
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_lookup_error_catches_key_error():
    code = """
caught = null
try:
    d = {}
    d["x"]
except LookupError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "'x'"


def test_lookup_error_catches_index_error():
    code = """
caught = null
try:
    l = []
    l[5]
except LookupError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "list index out of range"


def test_lookup_error_raisable_directly():
    code = """
caught = null
try:
    raise LookupError("custom")
except LookupError as e:
    caught = str(e)
"""
    interp = run_code(code)
    assert interp.env.get('caught') == "custom"
