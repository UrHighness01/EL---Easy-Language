"""Tests for chained assignment: a = b = c = 5

Currently this fails to parse -- the parser doesn't chain Assignment nodes.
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


def test_simple_chain():
    interp = run("a = b = c = 5\n")
    assert interp.env.get('a') == 5
    assert interp.env.get('b') == 5
    assert interp.env.get('c') == 5


def test_chain_with_expression():
    interp = run("a = b = 3 + 4\n")
    assert interp.env.get('a') == 7
    assert interp.env.get('b') == 7


def test_chain_reuses_last_value():
    interp = run("x = 10\ny = x = x + 5\n")
    assert interp.env.get('x') == 15
    assert interp.env.get('y') == 15
