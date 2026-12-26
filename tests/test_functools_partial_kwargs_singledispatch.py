"""Regression tests for functools gaps found while probing:

1. functools.partial() only ever accepted fixed positional args
   (`def partial(func, *fixed_args)`), so passing any fixed keyword
   argument (`functools.partial(pow, exp=2)`) raised "Unexpected
   keyword args: exp" at the partial() call site itself.

2. pow()'s builtin implementation required `exp` positionally
   (`args[1]`), so calling it with `exp` as a keyword (as partial's
   fix now allows) would have still crashed with an IndexError.

3. functools.singledispatch wasn't implemented at all ("Attribute
   'singledispatch' not found").
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_partial_with_fixed_keyword_arg(monkeypatch):
    env = run("""
import functools
p = functools.partial(pow, exp=2)
r = p(5)
""", monkeypatch)
    assert env["r"] == 25


def test_partial_fixed_kwarg_overridable_by_call(monkeypatch):
    env = run("""
import functools
def f(a, b=1, c=2):
    return (a, b, c)
p = functools.partial(f, b=10)
r1 = p(1)
r2 = p(1, c=99)
""", monkeypatch)
    assert env["r1"] == (1, 10, 2)
    assert env["r2"] == (1, 10, 99)


def test_pow_accepts_exp_as_keyword():
    from el.lexer import Lexer as L
    from el.parser import Parser as P
    interp = Interpreter()
    interp.exec(P(L("r = pow(2, exp=10)").lex()).parse())
    assert interp.env.get("r") == 1024


def test_singledispatch_dispatches_by_type(monkeypatch):
    env = run("""
import functools

@functools.singledispatch
def process(x):
    return "default"

@process.register(int)
def _(x):
    return "int: " + str(x)

@process.register(str)
def _(x):
    return "str: " + x

r_int = process(5)
r_str = process("hi")
r_default = process(5.5)
""", monkeypatch)
    assert env["r_int"] == "int: 5"
    assert env["r_str"] == "str: hi"
    assert env["r_default"] == "default"


def test_singledispatch_register_infers_type_from_annotation(monkeypatch):
    # Regression test: `@process.register` with no explicit type
    # argument (dispatch type inferred from the decorated function's
    # first-parameter annotation, e.g. `def _(x: int): ...`) silently
    # fell through to the default implementation instead of
    # registering - only the explicit `@process.register(int)` form
    # worked.
    env = run("""
import functools

@functools.singledispatch
def process(x):
    return "default: " + str(x)

@process.register
def _(x: int):
    return "int: " + str(x)

@process.register(str)
def _(x):
    return "str: " + x

r_int = process(5)
r_str = process("hi")
r_default = process(5.5)
""", monkeypatch)
    assert env["r_int"] == "int: 5"
    assert env["r_str"] == "str: hi"
    assert env["r_default"] == "default: 5.5"
