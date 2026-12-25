from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_rest_pattern_middle():
    code = """
vals = (1,2,3,4,5)
(a,*rest,b) = vals
"""
    interp = run(code)
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 5
    assert interp.env.get('rest') == [2,3,4]

def test_rest_pattern_edge_cases():
    code = """
vals = (1,2)
(*rest,last) = vals
"""
    interp = run(code)
    assert interp.env.get('rest') == [1]
    assert interp.env.get('last') == 2

def test_rest_pattern_too_short():
    code = """
vals = (1,)
(a,*mid,b) = vals
"""
    try:
        run(code)
        assert False, 'Expected mismatch'
    except RuntimeErrorEL as e:
        assert 'not enough values to unpack' in str(e).lower()
