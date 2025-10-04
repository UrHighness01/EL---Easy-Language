from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_list_comprehension():
    code = """
nums = [1,2,3]
squares = [x * x for x in nums]
"""
    interp = run(code)
    assert interp.env.get('squares') == [1,4,9]

def test_list_comprehension_with_condition():
    code = """
nums = [1,2,3,4]
evens = [x for x in nums if x % 2 == 0]
"""
    interp = run(code)
    assert interp.env.get('evens') == [2,4]
