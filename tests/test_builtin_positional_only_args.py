"""Regression tests: dict() silently ignored extra positional arguments,
and positional-only builtins silently ignored keyword arguments.

dict([('a', 1)], [('b', 2)]) returned {'a': 1} instead of raising
TypeError. next(iter([1]), default=9) ignored the default keyword and
returned 1 instead of raising TypeError; iter(obj, sentinel=2) ignored
the sentinel and returned a plain iterator; len/repr/id/ascii/callable/
isinstance/issubclass/abs/filter/dir also accepted arbitrary keywords
silently instead of raising TypeError.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


def catches_type_error(expr: str) -> bool:
    env = run(f"""
caught = false
try:
    r = {expr}
except TypeError:
    caught = true
""")
    return env["caught"] is True


# ── dict() positional argument limit ─────────────────────────────────────────

def test_dict_rejects_extra_positional_arguments():
    assert catches_type_error("dict([('a', 1)], [('b', 2)])")
    assert catches_type_error("dict({}, {})")


def test_dict_valid_forms_still_work():
    assert run_expr("dict()") == {}
    assert run_expr("dict([('a', 1)])") == {"a": 1}
    assert run_expr("dict([('a', 1)], b=2)") == {"a": 1, "b": 2}
    assert run_expr("dict(a=1)") == {"a": 1}


# ── positional-only builtins reject keyword arguments ────────────────────────

def test_builtins_reject_keyword_arguments():
    for expr in (
        "len([1], bogus=1)",
        "next(iter([1]), default=9)",
        "next(iter([1]), bogus=1)",
        "iter([1], sentinel=2)",
        "repr(1, bogus=1)",
        "id(1, bogus=1)",
        "ascii('x', bogus=1)",
        "callable(1, bogus=1)",
        "isinstance(1, int, bogus=1)",
        "issubclass(int, object, bogus=1)",
        "abs(-1, bogus=1)",
        "list(filter(lambda x: true, [1], bogus=1))",
        "dir([1], bogus=1)",
    ):
        assert catches_type_error(expr), expr


def test_builtins_valid_positional_forms_still_work():
    assert run_expr("len([1, 2])") == 2
    assert run_expr("next(iter([1, 2]))") == 1
    assert run_expr("next(iter([]), 9)") == 9
    assert run_expr("repr(1)") == "1"
    assert run_expr("ascii('x')") == "'x'"
    assert run_expr("callable(len)") is True
    assert run_expr("isinstance(1, int)") is True
    assert run_expr("issubclass(bool, int)") is True
    assert run_expr("abs(-5)") == 5
    assert run_expr("list(filter(lambda x: x > 1, [1, 2, 3]))") == [2, 3]
