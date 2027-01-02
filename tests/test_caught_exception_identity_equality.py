"""
Regression test: two separately-raised exceptions with equal args/messages
must NOT compare equal to each other, matching CPython where BaseException
doesn't override __eq__/__hash__ (default identity semantics). Previously
_ExceptionValue.__eq__ compared by underlying value, so
`except ValueError as e1: ... except ValueError as e2:` with the same
message incorrectly returned e1 == e2 -> True.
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


def test_two_exceptions_with_same_message_are_not_equal():
    interp = run(textwrap.dedent("""
    try:
        raise ValueError("x")
    except ValueError as e1:
        try:
            raise ValueError("x")
        except ValueError as e2:
            result_eq = (e1 == e2)
            result_is = (e1 is e2)
    """))
    assert interp.env.get('result_eq') is False
    assert interp.env.get('result_is') is False


def test_same_exception_object_equals_itself():
    interp = run(textwrap.dedent("""
    try:
        raise ValueError("x")
    except ValueError as e:
        result = (e == e)
    """))
    assert interp.env.get('result') is True


def test_exception_usable_as_dict_key_and_in_set():
    interp = run(textwrap.dedent("""
    try:
        raise ValueError("x")
    except ValueError as e:
        d = {}
        d[e] = "hit"
        found = d[e]
        s = {e}
        in_set = e in s
    """))
    assert interp.env.get('found') == "hit"
    assert interp.env.get('in_set') is True
