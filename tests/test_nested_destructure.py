from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL
import pytest


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_nested_simple():
    code = """

t = (1,(2,3))
(a,(b,c)) = t
"""
    interp = run(code)
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 2
    assert interp.env.get('c') == 3


def test_nested_list_rhs():
    code = """

t = [1,[2,3]]
(a,(b,c)) = t
"""
    interp = run(code)
    assert interp.env.get('b') == 2


def test_nested_arity_error():
    code = """

t = (1,(2,3,4))
(a,(b,c)) = t
"""
    with pytest.raises(RuntimeErrorEL):
        run(code)
