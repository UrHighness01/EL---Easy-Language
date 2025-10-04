from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    tokens = Lexer(code).lex()
    tree = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_list_multi_for_filter():
    code = """
xs = [1,2,3]
ys = [4,5]
prods = [x*y for x in xs for y in ys if (x*y) % 2 == 0]
"""
    interp = run(code)
    assert interp.env.get('prods') == [4, 8, 10, 12]  # only even products


def test_dict_multi_for_no_filter():
    code = """
xs = [1,2]
ys = [10,20]
d = {x: y for x in xs for y in ys}
"""
    interp = run(code)
    # last key wins per x (y will be last iter value 20)
    assert interp.env.get('d') == {1:20, 2:20}


def test_nested_if_each_clause():
    code = """
xs = [1,2,3]
ys = [1,2,3]
pairs = [(x, y) for x in xs if x > 1 for y in ys if y < 3]
"""
    interp = run(code)
    assert interp.env.get('pairs') == [(2,1),(2,2),(3,1),(3,2)]
