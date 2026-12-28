"""Regression tests for keyword/arity validation gaps in builtins.

Previously:
- hex()/oct()/bin() accepted the keyword `x` (their Python helper's
  parameter name) instead of rejecting keywords like CPython.
- round()/format() raised an uncatchable IndexError (or silently
  ignored unexpected keywords / extra positional arguments) instead of
  TypeError.
- eval()/exec() silently ignored `globals=`/`locals=` keywords, ignored
  unknown keywords, and accepted extra positional arguments.
- globals()/locals() silently ignored positional and keyword arguments.
- dir() silently ignored extra positional arguments.
- bytes() accepted the keyword `x`; bytearray() was a bare Python
  function that accepted `x=` (interpreting it as a length) and
  rejected `source=`.
- complex() silently ignored unexpected keywords.
- print() silently ignored unknown keywords, and printing non-str
  values to an EL file-like object raised a join TypeError.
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


def test_hex_oct_bin_reject_keyword_arguments():
    for expr in ("hex(x=1)", "oct(x=1)", "bin(x=1)"):
        assert catches_type_error(expr), expr
    assert run_expr("hex(255)") == "0xff"
    assert run_expr("oct(8)") == "0o10"
    assert run_expr("bin(5)") == "0b101"


def test_round_argument_validation():
    for expr in (
        "round()",
        "round(x=1.5)",
        "round(1.5, 1, 2)",
        "round(1.5, bogus=1)",
    ):
        assert catches_type_error(expr), expr
    assert run_expr("round(1.5)") == 2
    assert run_expr("round(number=1.5)") == 2
    assert run_expr("round(1.55, ndigits=1)") == 1.6
    assert run_expr("round(1.55, 1)") == 1.6


def test_format_argument_validation():
    for expr in (
        "format()",
        "format(1, x='')",
        "format(value=1)",
        "format(1, spec='')",
        "format(1, 'd', 2)",
    ):
        assert catches_type_error(expr), expr
    assert run_expr("format(255, 'x')") == "ff"
    assert run_expr("format(42)") == "42"


def test_dir_rejects_extra_positional_arguments():
    assert catches_type_error("dir(1, 2)")
    assert catches_type_error("dir(1, 2, 3)")
    assert "upper" in run_expr("dir('hello')")


def test_globals_and_locals_take_no_arguments():
    for expr in ("globals(1)", "globals(x=1)", "locals(1)", "locals(x=1)"):
        assert catches_type_error(expr), expr
    assert isinstance(run_expr("globals()"), dict)
    assert isinstance(run_expr("locals()"), dict)


def test_eval_exec_accept_globals_and_locals_keywords():
    env = run("""
r1 = eval("a + 1", globals={"a": 5})
r2 = eval("a + b", globals={"a": 5}, locals={"b": 2})
r3 = eval("b * 2", locals={"b": 4})
g = {}
exec("q = 2 + 3", globals=g)
r4 = g["q"]
l = {}
exec("w = 9", locals=l)
r5 = l.get("w")
""")
    assert env["r1"] == 6
    assert env["r2"] == 7
    assert env["r3"] == 8
    assert env["r4"] == 5
    assert env["r5"] == 9


def test_eval_exec_reject_bad_keywords_and_extra_args():
    for expr in (
        "eval()",
        "eval('1', x=1)",
        "eval('1', {}, {}, 4)",
        "eval('1', {}, globals={})",
        "eval('1', 5)",
        "exec()",
        "exec('1', x=1)",
        "exec('1', {}, {}, 4)",
        "exec('1', {}, globals={})",
    ):
        assert catches_type_error(expr), expr


def test_bytes_bytearray_keyword_validation():
    assert catches_type_error("bytes(x=1)")
    assert catches_type_error("bytearray(x=1)")
    assert catches_type_error("bytearray(bogus=1)")
    assert catches_type_error("bytearray(1, 2, 3, 4)")
    assert run_expr("bytes(source=[1, 2])") == b"\x01\x02"
    assert run_expr("bytearray(source=[1, 2])") == bytearray(b"\x01\x02")
    assert run_expr("bytearray(3)") == bytearray(3)
    assert run_expr("bytearray.fromhex('4869')") == bytearray(b"Hi")


def test_complex_keyword_validation():
    assert catches_type_error("complex(bogus=3)")
    assert catches_type_error("complex(1, 2, 3)")
    assert catches_type_error("complex(1, real=2)")
    assert catches_type_error("complex(1, imag=2, real=3)")
    assert run_expr("complex(real=1, imag=2)") == 1 + 2j


def test_print_rejects_unknown_keywords_and_stringifies_el_file():
    assert catches_type_error("print('x', bogus=2)")
    env = run("""
class Buf:
    def __init__():
        self.s = ""
    def write(t):
        self.s = self.s + t
b = Buf()
print(1, 2.5, "x", sep="-", end="!", file=b)
r = b.s
c = Buf()
print("a", "b", sep=null, file=c)
r2 = c.s
""")
    assert env["r"] == "1-2.5-x!"
    assert env["r2"] == "a b\n"


def test_print_catches_bad_sep_end_types():
    assert catches_type_error("print(1, sep=5)")
    assert catches_type_error("print(1, end=5)")
