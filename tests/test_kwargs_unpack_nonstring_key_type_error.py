"""
Regression test: f(**{1: "a"}) - a `**` unpack whose mapping has a
non-string key - previously silently stored the non-string key into the
callee's kwargs dict instead of raising, unlike CPython's
`TypeError: keywords must be strings`.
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


def test_double_star_unpack_nonstring_key_raises_type_error():
    interp = run(textwrap.dedent("""
    def f(**kwargs):
        return kwargs

    caught = "nothing"
    try:
        f(**{1: "a"})
    except TypeError as e:
        caught = str(e)
    """))
    assert interp.env.get("caught") == "keywords must be strings"


def test_double_star_unpack_nonstring_key_is_catchable_and_no_corruption():
    interp = run(textwrap.dedent("""
    def f(**kwargs):
        return kwargs

    result = "not reached"
    try:
        f(**{1: "a", "b": 2})
        result = "no error raised"
    except TypeError:
        result = "raised"
    """))
    assert interp.env.get("result") == "raised"


def test_double_star_unpack_all_string_keys_still_works():
    interp = run(textwrap.dedent("""
    def f(**kwargs):
        return kwargs

    r = f(**{"a": 1, "b": 2})
    """))
    assert interp.env.get("r") == {"a": 1, "b": 2}
