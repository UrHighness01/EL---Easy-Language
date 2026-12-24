"""Regression test: contextlib.suppress(SomeRealExceptionType) crashed
with "argument of type 'ZeroDivisionError' is not a container or
iterable" - its __exit__ matched by comparing str(exc) against the
given type via a broken `"value" in exc` / string-equality check that
never applies to a real raised Python exception (only to the
pre-existing EL "raise a plain string" idiom). Fixed by matching via
isinstance() for real types/classes, while still special-casing a
string `t` for backward compatibility with that idiom.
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


def test_suppress_real_exception_type():
    interp = run_code("""
import contextlib
ran_after = false
with contextlib.suppress(ZeroDivisionError):
    1 / 0
ran_after = true
""")
    assert interp.env.get("ran_after") is True


def test_suppress_does_not_catch_other_real_exception():
    interp = run_code("""
import contextlib
caught = false
try:
    with contextlib.suppress(ValueError):
        1 / 0
except ZeroDivisionError:
    caught = true
""")
    assert interp.env.get("caught") is True


def test_suppress_multiple_real_types():
    interp = run_code("""
import contextlib
ran_after = false
with contextlib.suppress(ValueError, ZeroDivisionError):
    raise ValueError("x")
ran_after = true
""")
    assert interp.env.get("ran_after") is True


def test_suppress_string_idiom_still_works():
    # Pre-existing EL idiom: raising/suppressing a plain string.
    interp = run_code("""
import contextlib
ran_after = false
with contextlib.suppress("ValueError"):
    raise "ValueError"
ran_after = true
""")
    assert interp.env.get("ran_after") is True
