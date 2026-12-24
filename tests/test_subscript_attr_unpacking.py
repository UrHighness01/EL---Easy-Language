"""Regression test: tuple-unpacking assignment whose targets are
subscripts or attributes (`d["a"], d["b"] = 1, 2`, `l[0], l[1] = l[1],
l[0]`, `obj.a, obj.b = obj.b, obj.a`) always raised "Unexpected token
COMMA" at parse time - the implicit-tuple-target detection only
recognized a plain variable name as the first (or any later) element,
never an Index or attribute-access expression.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_dict_subscript_targets():
    interp = run_code("""
d = {}
d["a"], d["b"] = 1, 2
""")
    assert interp.env.get("d") == {"a": 1, "b": 2}


def test_list_subscript_swap():
    interp = run_code("""
l = [10, 20]
l[0], l[1] = l[1], l[0]
""")
    assert interp.env.get("l") == [20, 10]


def test_attribute_targets_swap():
    interp = run_code("""
class Box:
    def __init__():
        self.a = 1
        self.b = 2
b = Box()
b.a, b.b = b.b, b.a
""")
    b = interp.env.get("b")
    assert b.get_attr("a") == 2
    assert b.get_attr("b") == 1


def test_three_subscript_targets():
    interp = run_code("""
d = {}
d["x"], d["y"], d["z"] = 1, 2, 3
""")
    assert interp.env.get("d") == {"x": 1, "y": 2, "z": 3}


def test_mixed_var_and_subscript_targets():
    interp = run_code("""
d = {}
a, d["b"] = 1, 2
""")
    assert interp.env.get("a") == 1
    assert interp.env.get("d") == {"b": 2}


def test_parenthesized_subscript_targets():
    interp = run_code("""
d = {}
(d["a"], d["b"]) = (1, 2)
""")
    assert interp.env.get("d") == {"a": 1, "b": 2}


def test_plain_variable_unpacking_still_works():
    interp = run_code("""
a, b, c = 1, 2, 3
""")
    assert interp.env.get("a") == 1
    assert interp.env.get("b") == 2
    assert interp.env.get("c") == 3
