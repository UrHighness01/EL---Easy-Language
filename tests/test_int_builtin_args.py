"""Tests for int() keyword/arity handling (base= keyword, extra args)."""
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


def test_int_accepts_base_keyword():
    assert run_expr('int("10", base=2)') == 2
    assert run_expr('int("ff", base=16)') == 255
    assert run_expr('int("101", base=2)') == 5


def test_int_accepts_positional_base():
    assert run_expr('int("10", 2)') == 2
    assert run_expr('int("ff", 16)') == 255


def test_int_positional_base_still_works_for_bytes():
    assert run_expr('int(b"101", base=2)') == 5


def test_int_no_args_still_zero():
    assert run_expr("int()") == 0


def test_int_dunder_dispatch_still_works():
    env = run("""
class Answer:
    def __int__():
        return 42

result = int(Answer())
""")
    assert env["result"] == 42


def test_int_base_keyword_validation_raises_type_error():
    env = run("""
caught_base_only = false
try:
    int(base=2)
except TypeError:
    caught_base_only = true

caught_extra_pos = false
try:
    int("10", 2, 3)
except TypeError:
    caught_extra_pos = true

caught_dup_base = false
try:
    int("10", 2, base=2)
except TypeError:
    caught_dup_base = true

caught_unknown_kw = false
try:
    int("10", base=2, foo=1)
except TypeError:
    caught_unknown_kw = true

caught_x_kw = false
try:
    int(x=5)
except TypeError:
    caught_x_kw = true

caught_non_string_base = false
try:
    int(10, base=2)
except TypeError:
    caught_non_string_base = true

caught_none_base = false
try:
    int("10", base=null)
except TypeError:
    caught_none_base = true

caught_dunder_with_base = false
class Answer:
    def __int__():
        return 42

try:
    int(Answer(), base=2)
except TypeError:
    caught_dunder_with_base = true
""")
    for name in (
        "caught_base_only",
        "caught_extra_pos",
        "caught_dup_base",
        "caught_unknown_kw",
        "caught_x_kw",
        "caught_non_string_base",
        "caught_none_base",
        "caught_dunder_with_base",
    ):
        assert env[name] is True, name
