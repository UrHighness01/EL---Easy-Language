import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(program)
    return interp


def test_in_operator_unhashable_instance_uses_real_class_name_in_dict():
    code = textwrap.dedent("""
    class Bad:
        def __hash__():
            raise TypeError("unhashable-ish")

    d = {}
    caught = null
    try:
        x = Bad() in d
    except TypeError as e:
        caught = str(e)
    """)
    interp = run_code(code)
    caught = interp.env.get("caught")
    assert caught is not None
    assert "el.interpreter.ELInstance" not in caught
    # CPython 3.14+ wraps a hash()-raised TypeError from a dict membership
    # test into "cannot use 'X' as a dict key (...)", naming the real
    # class - earlier versions (<=3.13) propagate it unwrapped. Either way
    # the original message must survive, and the class name (when CPython
    # does name it) must be the real EL class, not the internal ELInstance
    # wrapper type.
    assert "unhashable-ish" in caught
    if "dict key" in caught:
        assert "'Bad'" in caught


def test_in_operator_unhashable_instance_against_set():
    code = textwrap.dedent("""
    class Bad:
        def __hash__():
            raise TypeError("unhashable-ish")

    s = set()
    caught = null
    try:
        x = Bad() in s
    except TypeError as e:
        caught = str(e)
    """)
    interp = run_code(code)
    caught = interp.env.get("caught")
    assert caught is not None
    assert "el.interpreter.ELInstance" not in caught
