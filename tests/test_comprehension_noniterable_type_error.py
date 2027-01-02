"""
Regression test: comprehensions (list/dict/set/generator) over a non-iterable
object must raise a catchable TypeError, matching CPython, instead of an
internal uncatchable RuntimeErrorEL.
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


def test_list_comprehension_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        result = [x for x in 5]
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)


def test_dict_comprehension_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        result = {x: x for x in 5}
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)


def test_set_comprehension_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        result = {x for x in 5}
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)


def test_generator_expression_noniterable_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        gen = (x for x in 5)
        result = list(gen)
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)


def test_list_comprehension_noniterable_extra_clause_raises_catchable_type_error():
    code = textwrap.dedent("""
    result = null
    try:
        result = [x for y in [1] for x in 5]
    except TypeError as e:
        result = str(e)
    assert "int" in result
    assert "iterable" in result
    """)
    run(code)
