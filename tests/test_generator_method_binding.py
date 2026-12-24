from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_generator_method_sees_self():
    interp = run("""
class A:
    def __init__(val):
        self.val = val
    def __iter__():
        yield self.val
a = A(5)
r = list(a)
""")
    assert interp.env.get('r') == [5]


def test_generator_method_multiple_yields_see_self():
    interp = run("""
class Range3:
    def __init__(n):
        self.n = n
    def __iter__():
        i = 0
        while i < self.n:
            yield i
            i = i + 1
r3 = Range3(4)
r = list(r3)
""")
    assert interp.env.get('r') == [0, 1, 2, 3]


def test_yield_from_el_instance_with_iter():
    interp = run("""
class Tree:
    def __init__(val, left=null, right=null):
        self.val = val
        self.left = left
        self.right = right
    def __iter__():
        if self.left is not null:
            yield from self.left
        yield self.val
        if self.right is not null:
            yield from self.right
t = Tree(2, Tree(1), Tree(3))
r = list(t)
""")
    assert interp.env.get('r') == [1, 2, 3]


def test_generator_method_with_super():
    interp = run("""
class Base:
    def __init__(items):
        self.items = items
class Chain(Base):
    def __iter__():
        for it in self.items:
            yield from it
c = Chain([[1,2],[3,4]])
r = list(c)
""")
    assert interp.env.get('r') == [1, 2, 3, 4]
