from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_star_pattern_with_insufficient_values():
    code = """
vals = (1,)
(a,*mid,b) = vals
"""
    try:
        run(code)
        assert False, 'Expected mismatch due to insufficient values'
    except RuntimeErrorEL as e:
        assert 'mismatch' in str(e).lower() or 'values' in str(e).lower()
