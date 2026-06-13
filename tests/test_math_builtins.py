"""Tests for round(), divmod(), and pow() builtins in EL."""
import pytest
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


# ── round() ───────────────────────────────────────────────────────────────────

def test_round_int():
    assert run_expr("round(3)") == 3


def test_round_float_default():
    assert run_expr("round(3.7)") == 4


def test_round_float_ndigits():
    assert run_expr("round(3.14159, 2)") == 3.14


def test_round_float_ndigits_zero():
    assert run_expr("round(3.5, 0)") == 4.0


def test_round_negative_ndigits():
    assert run_expr("round(1234, -2)") == 1200


def test_round_negative_number():
    assert run_expr("round(-2.5)") == -2


def test_round_bankers():
    # Python uses banker's rounding: round half to even
    assert run_expr("round(0.5)") == 0
    assert run_expr("round(1.5)") == 2


# ── divmod() ──────────────────────────────────────────────────────────────────

def test_divmod_integers():
    v = run_expr("divmod(17, 5)")
    assert v == (3, 2)


def test_divmod_negative():
    v = run_expr("divmod(-7, 3)")
    assert v == (-3, 2)


def test_divmod_floats():
    v = run_expr("divmod(7.5, 2.5)")
    assert v == (3.0, 0.0)


def test_divmod_result_is_tuple():
    env = run("""
q, r = divmod(13, 4)
""")
    assert env["q"] == 3
    assert env["r"] == 1


def test_divmod_zero_remainder():
    v = run_expr("divmod(10, 5)")
    assert v == (2, 0)


# ── pow() ─────────────────────────────────────────────────────────────────────

def test_pow_two_args():
    assert run_expr("pow(2, 10)") == 1024


def test_pow_float():
    assert abs(run_expr("pow(2.0, 0.5)") - 1.4142135623730951) < 1e-10


def test_pow_negative_exp():
    assert run_expr("pow(2, -1)") == 0.5


def test_pow_modular():
    assert run_expr("pow(2, 10, 100)") == 24


def test_pow_modular_large():
    # Modular exponentiation: (3 ** 200) % 13
    expected = pow(3, 200, 13)
    assert run_expr(f"pow(3, 200, 13)") == expected


def test_pow_zero_exp():
    assert run_expr("pow(99, 0)") == 1


def test_pow_one_base():
    assert run_expr("pow(1, 1000)") == 1


# ── interaction ───────────────────────────────────────────────────────────────

def test_round_in_fstring():
    env = run("""
x = 3.14159
result = f"{round(x, 3)}"
""")
    assert env["result"] == "3.142"


def test_divmod_in_expression():
    env = run("""
total = 137
hours, mins = divmod(total, 60)
""")
    assert env["hours"] == 2
    assert env["mins"] == 17
