"""Regression test: an exception raised while calling into a Python
function/method through the FFI boundary (PythonFunction/PythonMethod)
was always flattened into a generic, untagged RuntimeErrorEL ("Error
calling X: ...") regardless of what was actually raised - so
`except TypeError:`/`except ValueError:`/etc. around such a call
could never catch the real exception, only a bare catch-all would.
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


def test_ffi_function_raising_value_error_is_catchable():
    interp = run_code("""
caught = null
try:
    int("not a number")
except ValueError as e:
    caught = str(e)
""")
    assert "invalid literal" in interp.env.values["caught"]


def test_ffi_functools_total_ordering_typeerror_is_catchable(monkeypatch=None):
    interp = run_code("""
import functools

caught = null
try:
    @functools.total_ordering
    class NoOrdering:
        def __eq__(other):
            return true
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.values["caught"] == "must define at least one ordering operation: < > <= >="
