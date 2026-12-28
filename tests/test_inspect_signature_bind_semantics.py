"""Regression tests for inspect.Signature.bind()/bind_partial() matching
CPython's BoundArguments semantics.

The FFI inspect wrapper previously eagerly baked default values into
BoundArguments.args/.kwargs and moved keyword-passed positional-or-keyword
arguments into .args. Real Python keeps only actually-supplied arguments
in .arguments (and derives .args/.kwargs from it); defaults are only
filled by apply_defaults().
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env


def test_bind_keeps_only_supplied_arguments():
    env = run_code("""
import inspect

def f(a=1, b=2, *args, k=3, **kw):
    pass

s = inspect.signature(f)

empty_args, empty_kwargs = (s.bind().args, s.bind().kwargs)
five_args, five_kwargs = (s.bind(5).args, s.bind(5).kwargs)
b_args, b_kwargs = (s.bind(b=9).args, s.bind(b=9).kwargs)
partial_b_args, partial_b_kwargs = (s.bind_partial(b=9).args, s.bind_partial(b=9).kwargs)
full_bound = s.bind(5, 6, 7, 8, k=1, x=2)
full_args, full_kwargs = (full_bound.args, full_bound.kwargs)
partial_empty = s.bind_partial()
partial_empty_args, partial_empty_kwargs = (partial_empty.args, partial_empty.kwargs)
""")
    assert env.get("empty_args") == []
    assert env.get("empty_kwargs") == {}
    assert env.get("five_args") == [5]
    assert env.get("five_kwargs") == {}
    assert env.get("b_args") == []
    assert env.get("b_kwargs") == {"b": 9}
    assert env.get("partial_b_args") == []
    assert env.get("partial_b_kwargs") == {"b": 9}
    assert env.get("full_args") == [5, 6, 7, 8]
    assert env.get("full_kwargs") == {"k": 1, "x": 2}
    assert env.get("partial_empty_args") == []
    assert env.get("partial_empty_kwargs") == {}


def test_bind_arguments_mapping_and_apply_defaults():
    env = run_code("""
import inspect

def f(a=1, b=2, *args, k=3, **kw):
    pass

s = inspect.signature(f)
bound = s.bind(5)
args_before = bound.args
kwargs_before = bound.kwargs
bound.apply_defaults()
args_after = bound.args
kwargs_after = bound.kwargs
arguments_after = bound.arguments

supplied = s.bind(5, 6, 7, k=1, x=2).arguments
""")
    assert env.get("args_before") == [5]
    assert env.get("kwargs_before") == {}
    assert env.get("args_after") == [5, 2]
    assert env.get("kwargs_after") == {"k": 3}
    arguments = env.get("arguments_after")
    assert arguments["a"] == 5
    assert arguments["b"] == 2
    assert arguments["args"] == []
    assert arguments["k"] == 3
    assert arguments["kw"] == {}
    supplied = env.get("supplied")
    assert supplied["a"] == 5
    assert supplied["b"] == 6
    assert supplied["args"] == [7]
    assert supplied["k"] == 1
    assert supplied["kw"] == {"x": 2}


def test_bind_rejects_invalid_calls_with_type_error():
    env = run_code("""
import inspect

def f(a, b=2, *, k=3):
    pass

s = inspect.signature(f)

multi = false
try:
    s.bind(1, a=2)
except TypeError:
    multi = true

missing = false
try:
    s.bind()
except TypeError:
    missing = true

extra_kw = false
try:
    s.bind(1, z=9)
except TypeError:
    extra_kw = true

too_many = false
try:
    s.bind(1, 2, 3)
except TypeError:
    too_many = true
""")
    assert env.get("multi") is True
    assert env.get("missing") is True
    assert env.get("extra_kw") is True
    assert env.get("too_many") is True


def test_bound_args_and_kwargs_round_trip_into_call():
    env = run_code("""
import inspect

def foo(a, b=10):
    return a + b

sig = inspect.signature(foo)
bound = sig.bind(5)
result = foo(*bound.args, **bound.kwargs)
""")
    assert env.get("result") == 15
