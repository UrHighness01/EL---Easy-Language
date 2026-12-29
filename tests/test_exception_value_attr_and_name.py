"""Caught-exception attribute details:

1. StopIteration.value carries the argument (generator return value),
   like real Python (None when no args, args[0] when several).
2. A missing attribute on a caught EL exception raises a catchable
   AttributeError with CPython's message (previously an uncatchable
   generic "Left side of '.' must be a module, class, or instance").
3. type(e).__name__ works for EL ExceptionClass exceptions too
   (previously raised the generic error since ExceptionClass lacked
   __name__); type(e) for a Python-backed exception already worked.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_generator_return_value_via_stopiteration_value():
    env = run("""
def g():
    yield 1
    return 42
gg = g()
next(gg)
r = null
try:
    next(gg)
except StopIteration as e:
    r = e.value
""")
    assert env["r"] == 42


def test_stopiteration_value_no_args_is_null():
    env = run("""
r = "unset"
try:
    raise StopIteration()
except StopIteration as e:
    r = e.value
""")
    assert env["r"] is None


def test_stopiteration_value_single_arg():
    env = run("""
r = null
try:
    raise StopIteration(5)
except StopIteration as e:
    r = e.value
""")
    assert env["r"] == 5


def test_stopiteration_value_multiple_args_uses_first():
    env = run("""
r = null
try:
    raise StopIteration(1, 2)
except StopIteration as e:
    r = e.value
""")
    assert env["r"] == 1


def test_non_stopiteration_has_no_value_attribute():
    env = run("""
r = "none"
try:
    try:
        raise ValueError("x")
    except ValueError as e:
        e.value
except AttributeError as e2:
    r = str(e2)
""")
    assert env["r"] == "'ValueError' object has no attribute 'value'"


def test_missing_attribute_on_caught_exception_is_catchable():
    env = run("""
r = "none"
try:
    try:
        raise ValueError("x")
    except ValueError as e:
        e.foobar
except AttributeError as e2:
    r = str(e2)
""")
    assert env["r"] == "'ValueError' object has no attribute 'foobar'"


def test_string_value_delegation_still_works():
    env = run("""
r = null
try:
    raise ValueError("hello")
except ValueError as e:
    r = e.startswith("he")
""")
    assert env["r"] is True


def test_type_name_for_el_exception_class():
    env = run("""
try:
    raise ValueError("hello")
except ValueError as e:
    r = type(e).__name__
""")
    assert env["r"] == "ValueError"


def test_type_name_for_stopiteration():
    env = run("""
try:
    raise StopIteration(5)
except StopIteration as e:
    r = [type(e).__name__, e.value]
""")
    assert env["r"] == ["StopIteration", 5]
