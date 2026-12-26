"""Regression test: operator.truth() flattened an ELInstance argument
into a plain dict of its fields via the generic FFI argument
conversion, so a custom __bool__ was never reached - truth() returned
whatever Python's bool() gave the field dict instead (e.g. False for
an instance with no fields at all, regardless of its __bool__).

Also covers the new ELInstance.__bool__ native dunder bridge this fix
depends on.
"""
import os
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    old = os.environ.get('EL_PURE_STDLIB')
    os.environ['EL_PURE_STDLIB'] = '0'
    try:
        interp = Interpreter()
        toks = Lexer(code).lex()
        program = Parser(toks).parse()
        interp.exec(program)
        return interp
    finally:
        if old is None:
            os.environ.pop('EL_PURE_STDLIB', None)
        else:
            os.environ['EL_PURE_STDLIB'] = old


def test_operator_truth_with_custom_bool():
    code = """
class Truthy:
    def __bool__():
        return true

class Falsy:
    def __bool__():
        return false

import operator
r1 = operator.truth(Truthy())
r2 = operator.truth(Falsy())
"""
    interp = run_code(code)
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is False


def test_operator_truth_without_bool_defaults_to_true():
    code = """
class NoProtocol:
    pass

import operator
r = operator.truth(NoProtocol())
"""
    interp = run_code(code)
    assert interp.env.get('r') is True
