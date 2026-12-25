"""Regression test: `except SomeError as e:` bound `e` to a full
traceback dump instead of the exception's real (empty) message when a
native Python exception raised with no message (e.g. bare `raise
NotImplementedError`) crossed a function-call boundary - the `or`
fallback in _el_pytype_binding_value treated an empty original message
as falsy and wrongly fell back to str(py_exc), which by then had
already been rewritten into a traceback dump by _augment_error.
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


def test_bare_raise_across_call_boundary_has_empty_message():
    interp = run_code("""
class Animal:
    def speak():
        raise NotImplementedError

caught = null
try:
    Animal().speak()
except NotImplementedError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == ""


def test_bare_raise_type_error_across_call_boundary_has_empty_message():
    interp = run_code("""
def f():
    raise TypeError

caught = "unset"
try:
    f()
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == ""
