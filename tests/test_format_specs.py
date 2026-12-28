"""Tests for format() builtin and f-string format specs in EL."""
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


# ── format() builtin ──────────────────────────────────────────────────────────

def test_format_float_2f():
    v = run_expr('format(3.14159, ".2f")')
    assert v == "3.14"


def test_format_float_4f():
    v = run_expr('format(1.0, ".4f")')
    assert v == "1.0000"


def test_format_int_hex():
    v = run_expr('format(255, "x")')
    assert v == "ff"


def test_format_int_hex_upper():
    v = run_expr('format(255, "X")')
    assert v == "FF"


def test_format_int_octal():
    v = run_expr('format(8, "o")')
    assert v == "10"


def test_format_int_binary():
    v = run_expr('format(10, "b")')
    assert v == "1010"


def test_format_int_width():
    v = run_expr('format(42, "8d")')
    assert v == "      42"


def test_format_str_right_align():
    v = run_expr('format("hi", ">10")')
    assert v == "        hi"


def test_format_str_left_align():
    v = run_expr('format("hi", "<10")')
    assert v == "hi        "


def test_format_str_center():
    v = run_expr('format("hi", "^10")')
    assert v == "    hi    "


def test_format_no_spec():
    v = run_expr('format(42)')
    assert v == "42"


def test_format_zero_pad():
    v = run_expr('format(7, "05d")')
    assert v == "00007"


def test_format_thousands_sep():
    v = run_expr('format(1000000, ",")')
    assert v == "1,000,000"


def test_format_percent():
    v = run_expr('format(0.75, ".1%")')
    assert v == "75.0%"


def test_format_scientific():
    v = run_expr('format(12345.6789, ".2e")')
    assert v == "1.23e+04"


# ── f-string format specs ─────────────────────────────────────────────────────

def test_fstring_float_spec():
    env = run("""
pi = 3.14159
result = f"{pi:.2f}"
""")
    assert env["result"] == "3.14"


def test_fstring_int_width():
    env = run("""
n = 42
result = f"{n:8d}"
""")
    assert env["result"] == "      42"


def test_fstring_hex():
    env = run("""
v = 255
result = f"{v:x}"
""")
    assert env["result"] == "ff"


def test_fstring_str_align():
    env = run("""
name = "EL"
result = f"{name:>10}"
""")
    assert env["result"] == "        EL"


def test_fstring_zero_pad():
    env = run("""
n = 7
result = f"{n:05d}"
""")
    assert env["result"] == "00007"


def test_fstring_mixed_parts():
    env = run("""
x = 3.14159
result = f"value={x:.3f}!"
""")
    assert env["result"] == "value=3.142!"


def test_fstring_no_spec_still_works():
    env = run("""
x = 42
result = f"x is {x}"
""")
    assert env["result"] == "x is 42"


def test_fstring_expression_no_spec():
    env = run("""
result = f"{1 + 2}"
""")
    assert env["result"] == "3"


def test_fstring_expression_with_spec():
    env = run("""
result = f"{1.0 / 3:.4f}"
""")
    assert env["result"] == "0.3333"


def test_fstring_multiple_specs():
    env = run("""
a = 3.14
b = 255
result = f"{a:.1f} and {b:x}"
""")
    assert env["result"] == "3.1 and ff"


def test_fstring_bad_format_code_raises_catchable_value_error():
    # Regression test: an invalid format code in an f-string spec
    # always raised an untyped RuntimeErrorEL ("Invalid format spec
    # '...'"), which `except ValueError:` couldn't catch - matching
    # real Python's f"{5:.2z}" raising a plain, catchable ValueError.
    env = run("""
caught = ""
try:
    x = f"{5:.2z}"
except ValueError as e:
    caught = str(e)
""")
    assert env["caught"] == "Unknown format code 'z' for object of type 'int'"


def test_format_builtin_preserves_value_error_type():
    # Regression test: builtin_format always coerced ValueError and
    # TypeError alike into a ValueError with different wording -
    # matching real Python's format(5, ".2z") raising a plain,
    # catchable ValueError with the original message.
    env = run("""
caught = ""
try:
    x = format(5, ".2z")
except ValueError as e:
    caught = str(e)
""")
    assert env["caught"] == "Unknown format code 'z' for object of type 'int'"


def test_format_builtin_preserves_type_error_type():
    env = run("""
class Thing:
    def __init__(v):
        self.v = v

caught = ""
try:
    x = format(Thing(5), ".2f")
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "unsupported format string passed to Thing.__format__"


def test_fstring_format_on_instance_without_format_dunder_raises_catchable_type_error():
    # Same bug, TypeError case: a non-empty format spec on an
    # ELInstance with no __format__ override raised an untyped
    # RuntimeErrorEL instead of a catchable TypeError.
    env = run("""
class Thing:
    def __init__(v):
        self.v = v

caught = ""
try:
    x = f"{Thing(5):.2f}"
except TypeError as e:
    caught = str(e)
""")
    assert env["caught"] == "unsupported format string passed to Thing.__format__"


def test_format_spec_must_be_str_rejects_non_string_specs():
    # Regression: builtin_format str()-coerced the format spec, so
    # format(5, 3) padded the number to "  5" (spec "3"), format(5, 3.5)
    # returned "x  " for strings, and format(5, None) raised ValueError -
    # where CPython requires a str spec and raises TypeError for any
    # other type (int, float, bool, None, bytes).
    env = run("""
caught_int = false
try:
    x = format(5, 3)
except TypeError:
    caught_int = true

caught_float = false
try:
    x = format("x", 3.5)
except TypeError:
    caught_float = true

caught_none = false
try:
    x = format(5, null)
except TypeError:
    caught_none = true

caught_bool = false
try:
    x = format(5, true)
except TypeError:
    caught_bool = true

caught_bytes = false
try:
    x = format(5, b"d")
except TypeError:
    caught_bytes = true
""")
    for name in ("caught_int", "caught_float", "caught_none", "caught_bool", "caught_bytes"):
        assert env[name] is True, name


def test_format_spec_must_be_str_rejects_elinstance_spec():
    # An EL instance with __str__ returning "03d" used to be str()-coerced
    # into a working format spec instead of being rejected as non-str.
    env = run("""
class Spec:
    def __str__():
        return "03d"

caught = false
try:
    x = format(5, Spec())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_format_valid_str_specs_still_work():
    env = run("""
a = format(5, "03d")
b = format(5)
c = format(5, "")
d = format(255, "x")
""")
    assert env["a"] == "005"
    assert env["b"] == "5"
    assert env["c"] == "5"
    assert env["d"] == "ff"


def test_format_custom_format_dunder_receives_str_spec():
    env = run("""
class Thing:
    def __init__(v):
        self.v = v
    def __format__(spec):
        return "spec=" + spec

a = format(Thing(1), "abc")
caught = false
try:
    b = format(Thing(1), 7)
except TypeError:
    caught = true
""")
    assert env["a"] == "spec=abc"
    assert env["caught"] is True
