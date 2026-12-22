"""Tests for yield from: generator delegation.

Python's 'yield from <iterable>' delegates iteration to a sub-iterable.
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


def test_yield_from_list():
    interp = run("""
def gen():
    yield from [1, 2, 3]
g = gen()
results = []
for x in g:
    results.append(x)
""")
    assert interp.env.get('results') == [1, 2, 3]


def test_yield_from_generator():
    interp = run("""
def sub():
    yield 1
    yield 2
def gen():
    yield from sub()
g = gen()
results = []
for x in g:
    results.append(x)
""")
    assert interp.env.get('results') == [1, 2]


def test_yield_from_empty():
    interp = run("""
def gen():
    yield from []
g = gen()
results = []
for x in g:
    results.append(x)
""")
    assert interp.env.get('results') == []
