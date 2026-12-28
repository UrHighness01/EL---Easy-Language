"""Regression tests for argument validation of higher-order builtins
(map/filter/reduce), non-callable callback errors, and slice() arity.

Previously filter(fn, seq, extra) silently ignored extra arguments,
map() silently ignored keyword arguments, map/filter/reduce raised an
uncatchable RuntimeErrorEL (not TypeError) for wrong argument counts,
reduce() silently ignored extra arguments beyond the initializer and
raised RuntimeErrorEL for an empty sequence, and passing a non-callable
value as the callback raised uncatchable RuntimeErrorEL ("Value is not
callable") instead of Python's catchable TypeError. slice() with the
wrong argument count also raised uncatchable RuntimeErrorEL.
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


def assert_catchable_type_error(body: str):
    interp = run_code(
        "caught = false\n"
        "try:\n"
        + "".join("    " + line + "\n" for line in body.splitlines())
        + "except TypeError as e:\n"
        "    caught = true\n"
    )
    assert interp.env.get("caught") is True


def test_map_rejects_keyword_arguments():
    assert_catchable_type_error(
        "r = list(map(lambda x: x, [1, 2], foo=1))"
    )


def test_map_missing_iterable_raises_type_error():
    assert_catchable_type_error("r = list(map(lambda x: x))")
    assert_catchable_type_error("r = list(map())")


def test_filter_rejects_extra_arguments():
    assert_catchable_type_error(
        "r = list(filter(lambda x: x, [1, 2], 3))"
    )


def test_filter_missing_or_extra_arguments_raise_type_error():
    assert_catchable_type_error("r = list(filter(lambda x: x))")
    assert_catchable_type_error(
        "r = list(filter(lambda x: x, [1], 2, 3))"
    )


def test_map_and_filter_non_callable_raises_type_error():
    assert_catchable_type_error("r = list(map(5, [1, 2]))")
    assert_catchable_type_error("r = list(filter(5, [1, 2]))")


def test_reduce_rejects_extra_arguments():
    assert_catchable_type_error(
        "r = reduce(lambda a, b: a + b, [1, 2], 0, 99)"
    )


def test_reduce_wrong_argument_count_raises_type_error():
    assert_catchable_type_error("r = reduce(lambda a, b: a + b)")


def test_reduce_empty_sequence_raises_type_error():
    assert_catchable_type_error("r = reduce(lambda a, b: a + b, [])")


def test_reduce_non_callable_raises_type_error():
    assert_catchable_type_error("r = reduce(5, [1, 2])")


def test_slice_wrong_argument_count_raises_type_error():
    assert_catchable_type_error("s = slice()")
    assert_catchable_type_error("s = slice(1, 2, 3, 4)")


def test_valid_map_filter_reduce_slice_still_work():
    interp = run_code("""
m = list(map(lambda x: x * 2, [1, 2, 3]))
f = list(filter(lambda x: x % 2 == 0, [1, 2, 3, 4]))
r = reduce(lambda a, b: a + b, [1, 2, 3], 10)
s = slice(1, 5, 2)
val = [0, 1, 2, 3, 4, 5][s]
""")
    assert interp.env.get("m") == [2, 4, 6]
    assert interp.env.get("f") == [2, 4]
    assert interp.env.get("r") == 16
    assert interp.env.get("val") == [1, 3]
