"""
Regression test: a comprehension's `for` clause destructuring a tuple of
the wrong length (e.g. `for a, b in [(1, 2, 3)]`) must raise a catchable
ValueError, matching CPython, instead of an internal uncatchable
RuntimeErrorEL.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_too_many_values_raises_catchable_value_error():
    interp = run(textwrap.dedent("""
    result = null
    try:
        x = [a for a, b in [(1, 2, 3)]]
    except ValueError as e:
        result = str(e)
    """))
    result = interp.env.get('result')
    assert "2" in result
    assert "3" in result


def test_not_enough_values_raises_catchable_value_error():
    interp = run(textwrap.dedent("""
    result = null
    try:
        x = [a for a, b, c in [(1, 2)]]
    except ValueError as e:
        result = str(e)
    """))
    result = interp.env.get('result')
    assert "3" in result
    assert "2" in result
