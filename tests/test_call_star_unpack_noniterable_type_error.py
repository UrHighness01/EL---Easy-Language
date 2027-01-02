"""
Regression test: calling a function with *x or **x where x is not an
iterable / mapping must raise a catchable TypeError, matching CPython,
instead of an internal uncatchable RuntimeErrorEL.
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


def test_star_unpack_noniterable_call_arg_raises_type_error():
    code = textwrap.dedent("""
    def f(*a, **k):
        return a

    result = null
    try:
        f(*5)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)


def test_double_star_unpack_nondict_call_arg_raises_type_error():
    code = textwrap.dedent("""
    def f(*a, **k):
        return k

    result = null
    try:
        f(**5)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "mapping" in result
    """)
    run(code)
