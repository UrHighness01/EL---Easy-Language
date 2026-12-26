"""Regression tests:
1. ELClass.__mro__ omitted the trailing `object` that real Python's
   type.__mro__ always ends with, even for single/no-inheritance
   classes.
2. EL's global `object` sentinel (a plain dict of default dunders) leaked
   its raw dict repr whenever nested inside another repr, such as inside
   a __mro__ or __bases__ tuple, instead of printing as <class 'object'>.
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


def test_mro_ends_with_object():
    code = """
class A:
    pass

class B:
    pass

class C(A, B):
    pass

mro_str = str(C.__mro__)
"""
    interp = run_code(code)
    assert interp.env.get('mro_str') == "(<class 'C'>, <class 'A'>, <class 'B'>, <class 'object'>)"


def test_bases_repr_shows_object_class():
    code = """
class A:
    pass

bases_str = str(A.__bases__)
"""
    interp = run_code(code)
    assert interp.env.get('bases_str') == "(<class 'object'>,)"
