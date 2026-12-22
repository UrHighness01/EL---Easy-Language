"""Tests for the `is` / `is not` identity operators.

Previously completely absent from the language: `is` wasn't a keyword
at all, so `x is null` raised "Undefined variable 'is'" (treated `is`
as a bare identifier/variable reference) and `x is not null` raised
"'not' must be followed by 'in' in this context".
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_is_null_true():
    interp = run("x = null\nr = x is null\n")
    assert interp.env.get('r') is True


def test_is_null_false():
    interp = run("x = 5\nr = x is null\n")
    assert interp.env.get('r') is False


def test_is_not_null():
    interp = run("x = 5\nr = x is not null\n")
    assert interp.env.get('r') is True


def test_is_same_list_object():
    interp = run("a = [1, 2]\nb = a\nr = a is b\n")
    assert interp.env.get('r') is True


def test_is_different_list_objects_with_equal_contents():
    # Equal value, but not the same object -- `is` must be identity, not ==.
    interp = run("a = [1, 2]\nb = [1, 2]\nr = a is b\n")
    assert interp.env.get('r') is False


def test_is_not_different_list_objects():
    interp = run("a = [1, 2]\nb = [1, 2]\nr = a is not b\n")
    assert interp.env.get('r') is True


def test_is_same_class_instance():
    interp = run("""
class X:
    def __init__():
        pass

a = X()
r = a is a
""")
    assert interp.env.get('r') is True


def test_is_different_class_instances():
    interp = run("""
class X:
    def __init__():
        pass

a = X()
b = X()
r = a is b
""")
    assert interp.env.get('r') is False


def test_identifier_starting_with_is_not_mistaken_for_keyword():
    interp = run("is_valid = true\nr = is_valid\n")
    assert interp.env.get('r') is True


def test_is_in_if_condition():
    interp = run("""
x = null
if x is null:
    r = "none"
else:
    r = "something"
""")
    assert interp.env.get('r') == "none"
