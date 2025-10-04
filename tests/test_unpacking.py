from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_star_arg_unpack():
    code = """

def add(a,b,c,d):
    return a+b+c+d

nums = [1,2]
res = add(0,*nums,3)
"""
    interp = run(code)
    assert interp.env.get('res') == 0+1+2+3


def test_kw_star_unpack():
    code = """

def show(a,b,c=5,d=6):
    return [a,b,c,d]

extra = {'c':10,'d':11}
res = show(1,2,**extra)
"""
    interp = run(code)
    assert interp.env.get('res') == [1,2,10,11]


def test_mixed_unpack():
    code = """

def foo(a,b,c=0,**kw):
    return [a,b,c,kw]

nums = [1]
kw = {'c':7,'x':9}
res = foo(*nums,2,**kw)
"""
    interp = run(code)
    assert interp.env.get('res') == [1,2,7,{'x':9}]
