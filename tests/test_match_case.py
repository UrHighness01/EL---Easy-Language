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


def test_class_pattern_single_keyword_field():
    # Regression: the parser only recognized `name: pattern` for class
    # pattern keyword fields, but Python's actual match syntax uses
    # `name=pattern` (e.g. `case Point(x=1):`) - `:` isn't valid there at
    # all, so every class pattern with a keyword field failed to parse.
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
match p:
    case Point(x=1):
        r = "matched"
    case _:
        r = "no match"
"""
    interp = run(code)
    assert interp.env.get('r') == 'matched'


def test_class_pattern_multiple_keyword_fields_and_binding():
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

def describe(p):
    match p:
        case Point(x=0, y=0):
            return "origin"
        case Point(x=0, y=y):
            return "on y-axis at " + str(y)
        case Point(x=x, y=0):
            return "on x-axis at " + str(x)
        case Point(x=x, y=y) if x == y:
            return "on diagonal"
        case Point():
            return "somewhere"

r0 = describe(Point(0, 0))
r1 = describe(Point(0, 5))
r2 = describe(Point(5, 0))
r3 = describe(Point(3, 3))
r4 = describe(Point(1, 2))
"""
    interp = run(code)
    assert interp.env.get('r0') == 'origin'
    assert interp.env.get('r1') == 'on y-axis at 5'
    assert interp.env.get('r2') == 'on x-axis at 5'
    assert interp.env.get('r3') == 'on diagonal'
    assert interp.env.get('r4') == 'somewhere'
