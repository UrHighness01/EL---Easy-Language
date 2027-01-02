"""
Regression: isinstance(e, ValueError) was always False for any exception
variable `e` bound by `except ValueError as e:`, because `e` is a
_ExceptionValue wrapper (not the bare exception dict), and
ExceptionClass.is_instance() only recognized the bare dict shape.
Matches CPython, where isinstance(e, ValueError) is True inside the
except block that caught it.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str) -> Interpreter:
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_isinstance_matches_caught_exception_own_type():
    interp = run(textwrap.dedent("""
    result = null
    try:
        raise ValueError("x")
    except ValueError as e:
        result = isinstance(e, ValueError)
    """))
    assert interp.env.get('result') is True


def test_isinstance_matches_caught_exception_base_types():
    interp = run(textwrap.dedent("""
    r1 = null
    r2 = null
    try:
        raise ValueError("x")
    except ValueError as e:
        r1 = isinstance(e, Exception)
        r2 = isinstance(e, BaseException)
    """))
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is True


def test_isinstance_false_for_unrelated_type():
    interp = run(textwrap.dedent("""
    result = null
    try:
        raise ValueError("x")
    except ValueError as e:
        result = isinstance(e, TypeError)
    """))
    assert interp.env.get('result') is False


def test_isinstance_matches_after_bare_reraise():
    interp = run(textwrap.dedent("""
    result = null
    try:
        try:
            raise ValueError("x")
        except ValueError as e:
            raise
    except ValueError as e2:
        result = isinstance(e2, ValueError)
    """))
    assert interp.env.get('result') is True
