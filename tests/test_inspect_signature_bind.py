"""Regression test: inspect.Signature.bind()/bind_partial() ("Object
'Signature' has no attribute 'bind'") weren't implemented at all,
despite real Python's inspect.Signature exposing both to map positional/
keyword call arguments onto a function's declared parameters.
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


def test_bind_fills_defaults_and_rejects_missing_required(capsys):
    code = """
import inspect

def foo(a, b=1):
    return a + b

sig = inspect.signature(foo)
bound = sig.bind(5, b=10)
print(foo(*bound.args, **bound.kwargs))

bound2 = sig.bind(5)
print(foo(*bound2.args, **bound2.kwargs))

try:
    sig.bind()
    print("no error")
except TypeError as e:
    print("caught", e)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["15", "6", "caught missing a required argument: 'a'"]


def test_bind_rejects_excess_positional_and_bind_partial_rejects_unknown_kwarg():
    # Regression test: Signature._bind() silently dropped extra positional
    # arguments (and could bind a positional value to a keyword-only
    # parameter), and bind_partial() skipped the unexpected-keyword check
    # entirely because it was gated on `not partial`. Real Python raises
    # TypeError for both in bind() and bind_partial() alike.
    interp = run_code("""
import inspect

def foo(a, b=2):
    pass

sig = inspect.signature(foo)

excess_pos = "no error"
try:
    sig.bind(1, 2, 3)
except TypeError:
    excess_pos = "caught"

partial_extra_kw = "no error"
try:
    sig.bind_partial(1, z=3)
except TypeError:
    partial_extra_kw = "caught"

partial_excess_pos = "no error"
try:
    sig.bind_partial(1, 2, 3)
except TypeError:
    partial_excess_pos = "caught"

def kwonly(a, *, k=1):
    pass

kwonly_sig = inspect.signature(kwonly)
kwonly_positional = "no error"
try:
    kwonly_sig.bind(1, 2)
except TypeError:
    kwonly_positional = "caught"

def vararg(a, *rest, k=1):
    pass

vararg_sig = inspect.signature(vararg)
valid_bound = vararg_sig.bind(1, 2, 3, k=9)
valid_partial = sig.bind_partial(1, b=5)
valid_kwonly = kwonly_sig.bind(1, k=7)
valid_bound_args = valid_bound.args
valid_bound_kwargs = valid_bound.kwargs
valid_partial_args = valid_partial.args
valid_partial_kwargs = valid_partial.kwargs
valid_kwonly_args = valid_kwonly.args
valid_kwonly_kwargs = valid_kwonly.kwargs
""")
    env = interp.env
    assert env.get("excess_pos") == "caught"
    assert env.get("partial_extra_kw") == "caught"
    assert env.get("partial_excess_pos") == "caught"
    assert env.get("kwonly_positional") == "caught"
    assert env.get("valid_bound_args") == [1, 2, 3]
    assert env.get("valid_bound_kwargs") == {"k": 9}
    assert env.get("valid_partial_args") == [1, 5]
    assert env.get("valid_partial_kwargs") == {}
    assert env.get("valid_kwonly_args") == [1]
    assert env.get("valid_kwonly_kwargs") == {"k": 7}
