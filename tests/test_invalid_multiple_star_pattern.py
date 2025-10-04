from el.lexer import Lexer
from el.parser import Parser, ParseError
from el.interpreter import Interpreter, RuntimeErrorEL


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_multiple_star_pattern_error():
    code = """
vals = (1,2,3)
(a,*mid,*mid2) = vals
"""
    try:
        run(code)
        assert False, 'Expected error for multiple star patterns'
    except (RuntimeErrorEL, ParseError) as e:
        assert 'multiple' in str(e).lower() or 'only one' in str(e).lower() or "'*'" in str(e)
