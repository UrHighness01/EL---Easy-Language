import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_multiple_positional_only_kwargs_named_together():
    # CPython's exact message: "f() got some positional-only arguments
    # passed as keyword arguments: 'a, b'" - naming ALL offending
    # positional-only params together, not just the first one found, and
    # not the unrelated "parameter 'a' is positional-only..." wording EL
    # used to raise instead. Verified against real CPython.
    code = textwrap.dedent("""
    def f(a, b, /, c, d):
        return a + b + c + d

    caught = null
    try:
        f(a=1, b=2, c=3, d=4)
    except TypeError as e:
        caught = str(e)
    """)
    interp = run(code)
    caught = interp.env.get("caught")
    assert caught == "f() got some positional-only arguments passed as keyword arguments: 'a, b'"


def test_single_positional_only_kwarg_still_uses_plural_message_shape():
    # CPython uses this same sentence (not a singular-only variant) even
    # for exactly one offending positional-only parameter.
    code = textwrap.dedent("""
    def f(a, /, b):
        return a + b

    caught = null
    try:
        f(a=1, b=2)
    except TypeError as e:
        caught = str(e)
    """)
    interp = run(code)
    caught = interp.env.get("caught")
    assert caught == "f() got some positional-only arguments passed as keyword arguments: 'a'"


def test_generator_function_positional_only_kwarg_error():
    code = textwrap.dedent("""
    def g(a, b, /, c):
        yield a + b + c

    caught = null
    try:
        list(g(a=1, b=2, c=3))
    except TypeError as e:
        caught = str(e)
    """)
    interp = run(code)
    caught = interp.env.get("caught")
    assert caught == "g() got some positional-only arguments passed as keyword arguments: 'a, b'"
