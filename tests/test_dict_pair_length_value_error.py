"""
Regression test: dict() built from an iterable of pairs must validate that
each element has exactly 2 items, raising a catchable ValueError with
CPython's exact wording - matching real Python's
"dictionary update sequence element #N has length M; 2 is required".

Previously dict([(1, 2, 3)]) silently truncated to {1: 2}, and
dict([[1]]) raised an uncaught IndexError instead of ValueError.
"""
import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str) -> Interpreter:
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_too_long_pair_raises_value_error():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        d = dict([(1, 2, 3)])
    except ValueError as e:
        caught = str(e)
    """))
    assert interp.env.get('caught') == "dictionary update sequence element #0 has length 3; 2 is required"


def test_too_short_pair_raises_value_error():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        d = dict([[1]])
    except ValueError as e:
        caught = str(e)
    """))
    assert interp.env.get('caught') == "dictionary update sequence element #0 has length 1; 2 is required"


def test_valid_pairs_still_work():
    interp = run(textwrap.dedent("""
    d = dict([(1, 2), (3, 4)])
    """))
    assert interp.env.get('d') == {1: 2, 3: 4}


def test_string_pairs_still_work():
    interp = run(textwrap.dedent("""
    d = dict(["ab", "cd"])
    """))
    assert interp.env.get('d') == {'a': 'b', 'c': 'd'}
