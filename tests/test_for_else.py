"""Tests for for...else clause.

Python's for loops can have an else clause that runs only if the loop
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


def test_for_else_no_break():
    interp = run("""
result = null
for x in [1, 2]:
    pass
else:
    result = true
""")
    assert interp.env.get('result') == True


def test_for_else_with_break():
    interp = run("""
result = null
for x in [1, 2, 3]:
    if x == 2:
        break
else:
    result = false
""")
    # else should NOT run because break was hit
    assert interp.env.get('result') is None


def test_for_else_empty_iterable():
    interp = run("""
result = null
for x in []:
    pass
else:
    result = true
""")
    # else runs when iterable is empty (loop completes zero iterations)
    assert interp.env.get('result') == True


def test_for_else_continue_does_not_suppress_else():
    interp = run("""
result = null
for x in [1, 2, 3]:
    if x == 2:
        continue
else:
    result = true
""")
    assert interp.env.get('result') is True


def test_for_else_nested_break_only_affects_inner_loop():
    interp = run("""
outer_else_ran = false
inner_else_ran = false
for i in [1, 2]:
    for j in [1, 2]:
        if j == 1:
            break
    else:
        inner_else_ran = true
else:
    outer_else_ran = true
""")
    assert interp.env.get('inner_else_ran') is False
    assert interp.env.get('outer_else_ran') is True
