"""
next() on an EL class instance without __next__ must raise a catchable
TypeError, matching CPython's next(obj) -> TypeError: 'X' object is not
an iterator, instead of an internal uncatchable RuntimeErrorEL.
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


def test_next_on_instance_without_dunder_next_raises_catchable_type_error():
    code = textwrap.dedent("""
    class Foo:
        pass

    result = null
    try:
        x = next(Foo())
        result = "no error"
    except TypeError as e:
        result = str(e)

    assert "Foo" in result
    assert "iterator" in result
    """)
    run(code)
