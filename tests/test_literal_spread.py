from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_dict_spread_at_start():
    interp = run("""
d = {"a": 1, "b": 2}
r = {**d, "c": 3}
""")
    assert interp.env.get('r') == {"a": 1, "b": 2, "c": 3}


def test_dict_spread_overrides_earlier_keys():
    interp = run("""
d = {"a": 1}
r = {"a": 0, **d}
""")
    assert interp.env.get('r') == {"a": 1}


def test_dict_spread_multiple():
    interp = run("""
r = {**{"a": 1}, **{"b": 2}}
""")
    assert interp.env.get('r') == {"a": 1, "b": 2}


def test_dict_spread_non_dict_raises_type_error():
    code = """
caught = false
try:
    r = {**[1, 2]}
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True


def test_list_spread_at_start():
    interp = run("""
l = [1, 2]
r = [*l, 3, 4]
""")
    assert interp.env.get('r') == [1, 2, 3, 4]


def test_list_spread_in_middle():
    interp = run("""
l = [1, 2]
r = [0, *l, 5]
""")
    assert interp.env.get('r') == [0, 1, 2, 5]


def test_list_spread_multiple():
    interp = run("""
l = [1, 2]
r = [*l, *l]
""")
    assert interp.env.get('r') == [1, 2, 1, 2]


def test_list_spread_non_iterable_raises_type_error():
    code = """
caught = false
try:
    r = [*5]
except TypeError:
    caught = true
"""
    interp = run(code)
    assert interp.env.get('caught') is True
