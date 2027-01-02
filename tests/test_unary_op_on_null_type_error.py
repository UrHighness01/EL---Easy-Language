"""
Regression test: unary -/+ on null must raise a catchable TypeError,
not an internal uncatchable RuntimeErrorEL, matching CPython's
`bad operand type for unary -/+: 'NoneType'`.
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


def test_unary_minus_on_null_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        x = -null
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "unary" in result
    assert "NoneType" in result
    """)
    run(code)


def test_unary_plus_on_null_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        x = +null
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "unary" in result
    assert "NoneType" in result
    """)
    run(code)
