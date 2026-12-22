"""Tests for multiple context managers in a single 'with' statement.

Python allows: with C() as a, C() as b:
EL currently fails on this.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_multi_with():
    interp = run("""
class C:
    def __enter__(self):
        return 42
    def __exit__(self, *args):
        pass
results = []
with C() as a, C() as b:
    results.append(a)
    results.append(b)
""")
    assert interp.env.get('results') == [42, 42]


def test_multi_with_exit_called():
    exited = []
    interp = run("""
class C:
    def __init__(self, name):
        self.name = name
    def __enter__(self):
        return self.name
    def __exit__(self, *args):
        exited.append(self.name)
exited = []
with C('a') as x, C('b') as y:
    results = [x, y]
""")
    assert interp.env.get('results') == ['a', 'b']
    assert sorted(interp.env.get('exited')) == ['a', 'b']
