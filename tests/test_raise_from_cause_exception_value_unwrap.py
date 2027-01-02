"""
Regression test: `raise X from e` where `e` was bound by `except Y as e:`
previously stored the internal `_ExceptionValue` wrapper directly as the
new exception's `__cause__`, so `type(exc.__cause__)` reported the generic
wrapper/Exception type instead of the real exception type (e.g.
ValueError), unlike CPython where `__cause__` is the original exception
object with its own type preserved.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_raise_from_preserves_cause_exception_type():
    interp = run(textwrap.dedent("""
    cause_type_name = null
    cause_str = null
    try:
        try:
            raise ValueError("inner")
        except ValueError as e:
            raise TypeError("outer") from e
    except TypeError as e2:
        cause_type_name = type(e2.__cause__).__name__
        cause_str = str(e2.__cause__)
    """))
    assert interp.env.get('cause_type_name') == 'ValueError'
    assert interp.env.get('cause_str') == 'inner'


def test_raise_from_cause_is_catchable_via_its_type():
    interp = run(textwrap.dedent("""
    caught = false
    try:
        try:
            raise KeyError("missing")
        except KeyError as e:
            raise RuntimeError("wrapped") from e
    except RuntimeError as e2:
        if isinstance(e2.__cause__, KeyError):
            caught = true
    """))
    assert interp.env.get('caught') is True
