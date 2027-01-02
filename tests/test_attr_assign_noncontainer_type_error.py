"""
Regression test: assigning an attribute on an object that doesn't support
arbitrary attribute assignment (e.g. an int) must raise a catchable
AttributeError, matching CPython, instead of an internal uncatchable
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


def test_attr_assign_on_int_raises_catchable_attribute_error():
    code = textwrap.dedent("""
    x = 5
    result = null
    try:
        x.foo = 10
        result = "no error"
    except AttributeError as e:
        result = str(e)
    assert "int" in result
    assert "attribute" in result
    """)
    run(code)


def test_nested_attr_assign_on_int_raises_catchable_attribute_error():
    code = textwrap.dedent("""
    class Obj:
        def __init__():
            self.x = 5

    o = Obj()
    result = null
    try:
        o.x.foo = 10
        result = "no error"
    except AttributeError as e:
        result = str(e)
    assert "int" in result
    """)
    run(code)


def test_attr_assign_type_error_async_path():
    code = textwrap.dedent("""
    result = null
    async def main():
        global result
        x = 5
        try:
            x.foo = 10
            result = "no error"
        except AttributeError as e:
            result = str(e)
    await main()
    assert "int" in result
    """)
    run(code)
