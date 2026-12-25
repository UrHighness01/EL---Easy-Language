"""Regression test: a failed `assert` statement raised a plain
RuntimeErrorEL with no el_pytype tag, so `except AssertionError as e:`
never matched it and the exception always propagated uncaught (even
though AssertionError is registered as a real catchable builtin).
Also covers that str(e) gives the plain assert message, not a
"(message, line)" tuple repr from the raw exception args.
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


def test_assert_with_message_is_catchable():
    interp = run_code("""
caught = null
try:
    assert 1 == 2, "custom msg"
except AssertionError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "custom msg"


def test_assert_without_message_is_catchable():
    interp = run_code("""
caught = null
try:
    assert false
except AssertionError as e:
    caught = str(e)
""")
    # A bare `assert cond` (no message) raises AssertionError with no
    # args at all in real Python - str(e) == "", not a placeholder
    # message.
    assert interp.env.get("caught") == ""


def test_dunder_debug_is_true():
    # Regression test: __debug__ wasn't defined at all ("Undefined
    # variable '__debug__'"), despite being a plain builtin in real
    # Python that's always True (EL has no equivalent of Python's -O
    # optimized mode that would make it False).
    interp = run_code("r = __debug__")
    assert interp.env.get("r") is True


def test_code_after_caught_assert_still_runs():
    interp = run_code("""
ran = false
try:
    assert false, "boom"
except AssertionError as e:
    pass
ran = true
""")
    assert interp.env.get("ran") is True
