"""Tests for builtin argument validation: bool/str zero-arg forms,
any/all arity, sum keywords/arity, divmod arity, min/max default with
multiple positional args, and bytes/bytearray encoding validation.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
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


# ── zero-argument builtins ───────────────────────────────────────────────────

def test_zero_arg_bool_and_str_match_cpython():
    assert run_expr("bool()") is False
    assert run_expr("str()") == ""
    # The other zero-arg container/type constructors already worked;
    # guard them against regressions alongside the bool/str fix.
    assert run_expr("int()") == 0
    assert run_expr("float()") == 0.0
    assert run_expr("bytes()") == b""
    assert run_expr("list()") == []
    assert run_expr("dict()") == {}
    assert run_expr("set()") == set()
    assert run_expr("tuple()") == ()


def test_bool_still_uses_truthiness_and_rejects_extra_args():
    assert run_expr("bool(0)") is False
    assert run_expr("bool(1)") is True
    assert catches_type_error("bool(1, 2)")
    assert catches_type_error("bool(x=1)")


def test_str_decodes_bytes_and_rejects_bad_args():
    assert run_expr('str(b"ab", "utf-8")') == "ab"
    assert run_expr('str(b"ab", encoding="utf-8")') == "ab"
    assert run_expr('str(b"\\xff", "utf-8", "ignore")') == ""
    assert catches_type_error("str(1, 2)")
    assert catches_type_error('str(1, "utf-8")')
    assert catches_type_error("str(unknown=1)")


# ── any/all ──────────────────────────────────────────────────────────────────

def test_any_all_accept_exactly_one_argument():
    assert run_expr("any([0, 1])") is True
    assert run_expr("all([1, 2])") is True
    assert run_expr("any([])") is False
    assert run_expr("all([])") is True


def test_any_all_reject_wrong_arity_and_keywords():
    for expr in ("any()", "any([1], [2])", "any(x=[1])",
                 "all()", "all([1], [2])", "all(x=[1])"):
        assert catches_type_error(expr), expr


# ── sum ──────────────────────────────────────────────────────────────────────

def test_sum_valid_forms():
    assert run_expr("sum([1, 2, 3])") == 6
    assert run_expr("sum([1, 2], 10)") == 13
    assert run_expr("sum([1, 2], start=10)") == 13


def test_sum_rejects_invalid_arguments():
    for expr in ("sum()", "sum(x=[1, 2])", "sum([1], 2, 3)",
                 "sum([1], foo=1)", "sum([1], 2, start=3)"):
        assert catches_type_error(expr), expr


# ── divmod ───────────────────────────────────────────────────────────────────

def test_divmod_valid_form():
    assert run_expr("divmod(7, 2)") == (3, 1)


def test_divmod_rejects_wrong_arity_and_keywords():
    for expr in ("divmod()", "divmod(7)", "divmod(7, 2, 3)",
                 "divmod(a=7, b=2)"):
        assert catches_type_error(expr), expr


# ── min/max ──────────────────────────────────────────────────────────────────

def test_min_max_default_rejects_multiple_positional_args():
    for expr in ("min(1, 2, default=3)", "max(1, 2, default=3)"):
        assert catches_type_error(expr), expr


def test_min_max_valid_default_key_and_iterable_forms():
    assert run_expr("min([], default=9)") == 9
    assert run_expr("max([], default=-1)") == -1
    assert run_expr("min(3, 1, 2)") == 1
    assert run_expr("max([1, -5, 3], key=abs)") == -5


def test_min_max_reject_unknown_keyword():
    for expr in ("min([1], foo=1)", "max([1], foo=1)"):
        assert catches_type_error(expr), expr


# ── bytes/bytearray encoding validation ──────────────────────────────────────

def test_bytes_valid_forms_still_work():
    assert run_expr("bytes()") == b""
    assert run_expr("bytes(3)") == b"\x00\x00\x00"
    assert run_expr("bytes([65, 66])") == b"AB"
    assert run_expr('bytes("hi")') == b"hi"
    assert run_expr('bytes("hi", "utf-8")') == b"hi"
    assert run_expr('bytes("hi", encoding="utf-8")') == b"hi"
    assert run_expr('bytearray("hi", "utf-8", "strict")') == bytearray(b"hi")


def test_bytes_rejects_encoding_without_string_source():
    for expr in (
        'bytes(3, "utf-8")',
        'bytes(3, encoding="utf-8")',
        'bytes(b"ab", "utf-8")',
        'bytearray(3, "utf-8")',
        'bytearray(3, encoding="utf-8")',
        'bytearray(b"ab", "utf-8")',
        'bytes([65], "utf-8")',
    ):
        assert catches_type_error(expr), expr


def test_bytes_rejects_non_str_encoding_and_errors():
    for expr in (
        "bytes(3, 4)",
        'bytes("hi", 4)',
        'bytes(errors="strict")',
        'bytearray(errors="strict")',
    ):
        assert catches_type_error(expr), expr
