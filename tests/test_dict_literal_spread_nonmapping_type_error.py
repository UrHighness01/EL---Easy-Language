"""
Regression test: {**x} in a dict literal where x is not a mapping must
raise CPython's exact TypeError message ('object is not a mapping'),
not EL's old generic "Cannot unpack non-dict..." wording.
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


def test_dict_literal_spread_int_raises_is_not_a_mapping():
    interp = run(textwrap.dedent("""
    result = null
    try:
        d = {**5}
    except TypeError as e:
        result = str(e)
    """))
    assert interp.env.get('result') == "'int' object is not a mapping"


def test_dict_literal_spread_list_raises_is_not_a_mapping():
    interp = run(textwrap.dedent("""
    result = null
    try:
        d = {**[1, 2]}
    except TypeError as e:
        result = str(e)
    """))
    assert interp.env.get('result') == "'list' object is not a mapping"


def test_dict_literal_spread_real_dict_still_works():
    interp = run(textwrap.dedent("""
    a = {"x": 1}
    b = {"y": 2}
    merged = {**a, **b}
    """))
    assert interp.env.get('merged') == {"x": 1, "y": 2}
