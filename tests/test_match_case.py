from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_match_literal_and_wildcard():
    code = """
match 2:
    case 1:
        x = 'one'
    case 2:
        x = 'two'
    case _:
        x = 'other'
"""
    interp = run(code)
    assert interp.env.get('x') == 'two'


def test_match_tuple_and_guard():
    code = """
match (1, 2):
    case (a, b) if a < b:
        s = a + b
"""
    interp = run(code)
    assert interp.env.get('s') == 3


def test_match_dict_pattern():
    code = """
d = {"k": 10, "z": 0}
match d:
    case {"k": v}:
        r = v
"""
    interp = run(code)
    assert interp.env.get('r') == 10
