"""Regression test: operator.index(), operator.length_hint(), and the
in-place operator functions (iadd/isub/imul/itruediv/ifloordiv/imod/
ipow/iand/ior/ixor/iconcat) weren't exported at all, despite real
Python's operator module exposing all of them.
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


def test_index_and_length_hint(capsys):
    code = """
import operator
print(operator.index(5))
print(operator.length_hint([1, 2, 3]))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["5", "3"]


def test_inplace_operator_functions(capsys):
    code = """
import operator
print(operator.iadd(1, 2))
print(operator.imul(3, 4))
print(operator.ior(1, 2))
print(operator.iconcat([1], [2]))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["3", "12", "3", "[1, 2]"]


def test_length_hint_dispatches_to_el_dunder(capsys):
    """operator.length_hint(obj) on an EL class instance must call its
    own __length_hint__/__len__ dunder, matching real Python - the FFI
    wrapper previously delegated straight to Python's operator module,
    which has no way to see an ELInstance's method, always returning
    the default instead."""
    code = """
import operator

class LH:
    def __length_hint__():
        return 42

class WithLen:
    def __len__():
        return 7

class Neither:
    pass

print(operator.length_hint(LH()))
print(operator.length_hint(WithLen()))
print(operator.length_hint(Neither(), 99))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["42", "7", "99"]
