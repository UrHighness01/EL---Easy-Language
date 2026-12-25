"""Regression tests for __slots__ enforcement: a class declaring
__slots__ previously accepted it as an inert class attribute and never
actually restricted which attributes an instance could hold - assigning
an undeclared attribute silently succeeded instead of raising
AttributeError, unlike real Python.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_slots_allows_declared_attributes():
    interp = run("""
class Point:
    __slots__ = ("x", "y")
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
result = [p.x, p.y]
""")
    assert interp.env.get("result") == [1, 2]


def test_slots_rejects_undeclared_attribute():
    interp = run("""
class Point:
    __slots__ = ("x", "y")
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
caught = false
try:
    p.z = 5
except AttributeError:
    caught = true
""")
    assert interp.env.get("caught") is True


def test_class_without_slots_allows_any_attribute():
    interp = run("""
class Free:
    def __init__():
        self.a = 1

f = Free()
f.b = 2
result = [f.a, f.b]
""")
    assert interp.env.get("result") == [1, 2]


def test_slots_with_dict_opts_back_into_free_form():
    interp = run("""
class Flexible:
    __slots__ = ("x", "__dict__")
    def __init__(x):
        self.x = x

f = Flexible(1)
f.y = 2
result = [f.x, f.y]
""")
    assert interp.env.get("result") == [1, 2]


def test_slots_instance_has_no_dict_attribute():
    """A __slots__-only instance previously returned {} for __dict__
    instead of raising AttributeError like real Python - get_attr had
    a blanket "return self.fields if ... else {}" with no slots check.
    """
    interp = run("""
class Vec:
    __slots__ = ("x", "y")

v = Vec()
caught = false
try:
    v.__dict__
except AttributeError:
    caught = true
""")
    assert interp.env.get("caught") is True


def test_slots_with_dict_still_exposes_dict_attribute():
    interp = run("""
class Flexible:
    __slots__ = ("x", "__dict__")
    def __init__(x):
        self.x = x
        self.y = 2

f = Flexible(1)
result = f.__dict__
""")
    assert interp.env.get("result") == {"x": 1, "y": 2}
