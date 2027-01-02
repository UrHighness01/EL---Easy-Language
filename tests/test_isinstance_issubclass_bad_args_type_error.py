"""
isinstance()/issubclass() with a bad second/first argument must raise a
catchable TypeError, matching CPython, instead of an internal uncatchable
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


def test_isinstance_noninstance_class_arg_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        isinstance(5, 5)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "isinstance" in result
    """)
    run(code)


def test_isinstance_instance_as_class_arg_raises_catchable_type_error():
    code = textwrap.dedent("""
    class Foo:
        def method(self):
            return 1

    result = null
    try:
        isinstance(5, Foo())
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "isinstance" in result
    """)
    run(code)


def test_issubclass_noninstance_class_arg_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        issubclass(5, int)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "issubclass" in result
    """)
    run(code)


def test_issubclass_noninstance_first_arg_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        issubclass("not a class", int)
        result = "no error"
    except TypeError as e:
        result = str(e)
    assert "issubclass" in result
    """)
    run(code)
