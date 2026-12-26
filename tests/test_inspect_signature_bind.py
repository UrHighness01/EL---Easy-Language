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
