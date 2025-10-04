from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter

def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp

def test_basic_class_and_instance():
    code = """
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y
    def norm():
        return (self.x*self.x + self.y*self.y) ** 0.5

p = Point(3, 4)
n = p.norm()
"""
    interp = run(code)
    assert abs(interp.env.get('n') - 5.0) < 1e-9

def test_inheritance_and_method_override():
    code = """
class A:
    def val():
        return 1

class B(A):
    def val():
        return self.base_val + super_val

# emulate 'super' by fetching from base
# base method value (simulate simple super by direct class attr)
base_val = A.val()
self = {'base_val': base_val}
super_val = 1
b = B()
x = b.val()
"""
    interp = run(code)
    assert interp.env.get('x') == 2
