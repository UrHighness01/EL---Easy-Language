"""Tests for while...else clause.

Python's while loops can have an else clause that runs only if the loop
completed normally (no break).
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


def test_while_else_no_break():
    interp = run("""
result = null
n = 0
while n < 2:
    n = n + 1
else:
    result = true
""")
    assert interp.env.get('result') == True


def test_while_else_with_break():
    interp = run("""
result = null
n = 0
while n < 10:
    if n == 3:
        break
    n = n + 1
else:
    result = false
""")
    # else should NOT run because break was hit
    assert interp.env.get('result') is None


def test_while_else_never_enters():
    interp = run("""
result = null
while false:
    pass
else:
    result = true
""")
    # else runs when condition is False from the start
    assert interp.env.get('result') == True
