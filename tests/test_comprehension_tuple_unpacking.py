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


def test_list_comprehension_nested_tuple_unpacking():
    """`a, (b, c) for a, (b, c) in pairs` previously raised "Expected
    loop variable in comprehension" - the comprehension loop-variable
    parser only accepted a flat tuple-unpacking pattern, never a
    nested sub-pattern.
    """
    code = """
pairs = [(1, (2, 3)), (4, (5, 6))]
r = [a + b + c for a, (b, c) in pairs]
"""
    interp = run(code)
    assert interp.env.get('r') == [6, 15]


def test_dict_comprehension_nested_tuple_unpacking():
    code = """
pairs = [(1, (2, 3)), (4, (5, 6))]
r = {a: b + c for a, (b, c) in pairs}
"""
    interp = run(code)
    assert interp.env.get('r') == {1: 5, 4: 11}


def test_set_comprehension_nested_tuple_unpacking():
    code = """
pairs = [(1, (2, 3)), (4, (5, 6))]
r = {b + c for a, (b, c) in pairs}
"""
    interp = run(code)
    assert interp.env.get('r') == {5, 11}


def test_generator_expression_nested_tuple_unpacking():
    code = """
pairs = [(1, (2, 3)), (4, (5, 6))]
g = (a + b + c for a, (b, c) in pairs)
total = sum(g)
"""
    interp = run(code)
    assert interp.env.get('total') == 21


def test_deeply_nested_tuple_unpacking_in_comprehension():
    code = """
data = [(1, (2, (3, 4)))]
r = [a + b + c + d for a, (b, (c, d)) in data]
"""
    interp = run(code)
    assert interp.env.get('r') == [10]


def test_comprehension_loop_var_with_list_literal_sub_pattern():
    """`for [a, b] in pairs` - a bracket-literal comprehension loop
    variable, just as valid in Python as `(a, b)` - previously crashed
    with "Expected loop variable in comprehension": only the
    parenthesized sub-pattern form was recognized.
    """
    code = """
r = [x for [a, b] in [[1,2],[3,4]] for x in (a, b)]
"""
    interp = run(code)
    assert interp.env.get('r') == [1, 2, 3, 4]


def test_comprehension_loop_var_with_mixed_paren_and_bracket_patterns():
    code = """
data = [(1, [2, 3])]
r = [a + b + c for a, [b, c] in data]
"""
    interp = run(code)
    assert interp.env.get('r') == [6]
