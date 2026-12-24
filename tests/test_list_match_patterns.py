from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_list_pattern_basic():
    interp = run("""
match [1, 2, 3]:
    case [1, 2, 3]:
        r = "matched"
    case _:
        r = "no match"
""")
    assert interp.env.get('r') == "matched"


def test_list_pattern_with_star_rest():
    interp = run("""
match [1, 2, 3]:
    case [1, *rest]:
        r = rest
""")
    assert interp.env.get('r') == [2, 3]


def test_list_pattern_with_star_rest_at_end():
    interp = run("""
match [1, 2, 3, 4]:
    case [*init, 4]:
        r = init
""")
    assert interp.env.get('r') == [1, 2, 3]


def test_list_pattern_matches_runtime_tuple_too():
    interp = run("""
match (1, 2, 3):
    case [1, *rest]:
        r = rest
""")
    assert interp.env.get('r') == [2, 3]


def test_list_pattern_with_variable_binding():
    interp = run("""
match [1, 2]:
    case [a, b]:
        r = a + b
""")
    assert interp.env.get('r') == 3


def test_list_pattern_no_match_falls_through():
    interp = run("""
match [1, 2]:
    case [1, 2, 3]:
        r = "wrong"
    case _:
        r = "fallthrough"
""")
    assert interp.env.get('r') == "fallthrough"
