"""Regression test: isinstance(obj, SomeBuiltinExceptionPlaceholder) raised
"isinstance() arg 2 must be a class or tuple of classes" for EL's
ExceptionClass placeholders (ValueError, RuntimeError, BaseException, ...)
even when checking against a real raised exception, since
_el_isinstance_check only handled ELClass/real-Python-type second
arguments. This also broke contextlib.suppress(ValueError) for a real
ValueError, and more generally any pure-EL code trying to check a caught
exception's type by name via isinstance() instead of except-matching.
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


def test_isinstance_matches_real_python_exception_by_name():
    interp = run_code("""
r = null
try:
    1 / 0
except Exception as e:
    r = isinstance(e, ZeroDivisionError)
""")
    assert interp.env.get("r") is True


def test_isinstance_rejects_mismatched_exception_class():
    interp = run_code("""
r = null
try:
    1 / 0
except Exception as e:
    r = isinstance(e, ValueError)
""")
    assert interp.env.get("r") is False


def test_isinstance_matches_el_dict_style_exception_object_directly():
    # The dict-style EL exception value itself (before TryExcept unwraps
    # it to its bare message for the `as e` binding) should match by name.
    interp = run_code("""
exc = ValueError("boom")
r = isinstance(exc, ValueError)
""")
    assert interp.env.get("r") is True
