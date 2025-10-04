from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_star_at_start():
    code = """
vals = (1,2,3)
(*rest,last) = vals
"""
    interp = run(code)
    assert interp.env.get('rest') == [1,2]
    assert interp.env.get('last') == 3


def test_star_at_end():
    code = """
vals = (1,2,3,4)
(first,*rest) = vals
"""
    interp = run(code)
    assert interp.env.get('first') == 1
    assert interp.env.get('rest') == [2,3,4]


def test_star_only():
    code = """
vals = (1,2,3)
(*rest,) = vals
"""
    interp = run(code)
    assert interp.env.get('rest') == [1,2,3]
