"""Regression test: operator.pos/neg/invert/inv/index didn't dispatch
to an EL class instance's __pos__/__neg__/__invert__/__index__ - they
either flattened the instance to a plain dict (via the generic FFI
conversion) or passed the bare ELInstance straight to Python's real
operator module, which has no way to call an EL method, crashing with
"bad operand type for unary -: 'dict'"/"'ELInstance'".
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


def test_pos_neg_invert_dispatch_to_el_dunders(capsys):
    code = """
import operator

class Num:
    def __pos__():
        return "pos_called"
    def __neg__():
        return "neg_called"
    def __invert__():
        return "invert_called"

n = Num()
print(operator.pos(n))
print(operator.neg(n))
print(operator.invert(n))
print(operator.inv(n))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["pos_called", "neg_called", "invert_called", "invert_called"]


def test_index_dispatches_to_el_dunder(capsys):
    code = """
import operator

class Idx:
    def __index__():
        return 7

print(operator.index(Idx()))
print(operator.index(5))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["7", "5"]
