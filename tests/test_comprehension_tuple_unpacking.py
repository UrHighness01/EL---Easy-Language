from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_list_comprehension_tuple_unpacking():
    code = """
pairs = [(1, 2), (3, 4)]
sums = [a + b for a, b in pairs]
"""
    interp = run(code)
    assert interp.env.get('sums') == [3, 7]

def test_list_comprehension_tuple_unpacking_with_condition():
    code = """
pairs = [(1, 2), (3, 4), (5, 1)]
sums = [a + b for a, b in pairs if a != b]
"""
    interp = run(code)
    assert interp.env.get('sums') == [3, 7, 6]

def test_dict_comprehension_tuple_unpacking():
    code = """
d = {1: 2, 3: 4}
r = {k: v * 2 for k, v in items(d)}
"""
    interp = run(code)
    assert interp.env.get('r') == {1: 4, 3: 8}

def test_set_comprehension_tuple_unpacking():
    code = """
pairs = [(1, 2), (3, 4)]
s = {a + b for a, b in pairs}
"""
    interp = run(code)
    assert interp.env.get('s') == {3, 7}

def test_generator_expression_tuple_unpacking():
    code = """
pairs = [(1, 2), (3, 4)]
g = (a + b for a, b in pairs)
total = sum(g)
"""
    interp = run(code)
    assert interp.env.get('total') == 10

def test_list_comprehension_tuple_unpacking_extra_for_clause():
    code = """
outer = [(1, 2), (3, 4)]
inner = [10, 20]
r = [a + b + c for a, b in outer for c in inner]
"""
    interp = run(code)
    assert interp.env.get('r') == [13, 23, 17, 27]
