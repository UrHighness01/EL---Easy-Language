from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str) -> Interpreter:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_basic_class_pattern_by_name_and_bind_attrs():
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(2, 5)
res = null
match p:
    case Point(a, b):
        res = a + b
"""
    interp = run(code)
    assert interp.env.get('res') == 7


def test_class_pattern_with_wildcard_and_inheritance():
    code = """
class A:
    def __init__(x):
        self.x = x

class B(A):
    pass

obj = B(10)
ok = false
match obj:
    case A(_,):
        ok = true
"""
    interp = run(code)
    assert interp.env.get('ok') is True


def test_class_pattern_with_keyword_fields():
    code = """
class Rect:
    def __init__(w, h):
        self.w = w
        self.h = h

r = Rect(3, 4)
area = 0
match r:
    case Rect(w: a, h: b):
        area = a * b
"""
    interp = run(code)
    assert interp.env.get('area') == 12
