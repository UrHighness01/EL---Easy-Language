"""
Regression test: `e.__class__` on a caught EL exception must match
`type(e)`, both resolving to the EL ExceptionClass (e.g. ValueError),
matching real Python where type(e) is e.__class__. Previously the
generic attribute-access fallback returned the internal _ExceptionValue
wrapper's own Python class instead.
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


def test_caught_exception_class_matches_type():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        raise ValueError("boom")
    except ValueError as e:
        caught = e
    same = type(caught) == caught.__class__
    """))
    assert interp.env.get('same') is True


def test_caught_exception_class_constructs_same_type():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        raise ValueError("boom")
    except ValueError as e:
        caught = e
    cls = caught.__class__
    new_exc = cls("other")
    is_val = isinstance(new_exc, ValueError)
    """))
    assert interp.env.get('is_val') is True


def test_caught_exception_class_name():
    interp = run(textwrap.dedent("""
    caught = null
    try:
        raise TypeError("x")
    except TypeError as e:
        caught = e
    name = caught.__class__.__name__
    """))
    assert interp.env.get('name') == 'TypeError'
