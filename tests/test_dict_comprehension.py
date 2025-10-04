from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_dict_comprehension():
    code = """
xs = [1,2,3]
d = {x: x*x for x in xs}
"""
    interp = run(code)
    assert interp.env.get('d') == {1:1,2:4,3:9}


def test_dict_comprehension_with_filter():
    code = """
xs = [1,2,3,4,5]
d = {x: x for x in xs if x % 2 == 0}
"""
    interp = run(code)
    assert interp.env.get('d') == {2:2,4:4}


def test_dict_comprehension_overwrite_keys():
    code = """
xs = [1,2,2]
d = {x: x+1 for x in xs}
"""
    interp = run(code)
    assert interp.env.get('d') == {1:2,2:3}
