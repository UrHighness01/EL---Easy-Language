"""Regression test: the generic descriptor protocol (a plain class
defining __get__/__set__, used as a class attribute on another class)
must be dispatched, matching Python. Previously only EL's own built-in
descriptor wrappers (property/staticmethod/classmethod) were handled -
a hand-written descriptor class (e.g. a Django/SQLAlchemy-style field
descriptor) was invisible to attribute access/assignment entirely,
silently falling back to plain instance __dict__ storage.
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


def test_data_descriptor_get_and_set_dispatch():
    code = """
class Doubling:
    def __init__(name):
        self.name = name
    def __get__(obj, objtype=null):
        if obj is null:
            return self
        return get(obj.__dict__, self.name, 0)
    def __set__(obj, value):
        obj.__dict__[self.name] = value * 2

class Widget:
    x = Doubling("x")

w = Widget()
w.x = 5
result = w.x
"""
    interp = run_code(code)
    assert interp.env.get("result") == 10


def test_data_descriptor_takes_priority_over_instance_dict():
    # A data descriptor (defines __set__) intercepts assignment, so the
    # instance's own __dict__ never actually holds `x` directly - only
    # the doubled value the descriptor itself wrote into it.
    code = """
class Doubling:
    def __init__(name):
        self.name = name
    def __get__(obj, objtype=null):
        if obj is null:
            return self
        return get(obj.__dict__, self.name, 0)
    def __set__(obj, value):
        obj.__dict__[self.name] = value * 2

class Widget:
    x = Doubling("x")

w = Widget()
w.x = 3
w.x = 4
result = w.x
"""
    interp = run_code(code)
    assert interp.env.get("result") == 8


def test_non_data_descriptor_yields_to_instance_dict():
    # A descriptor with only __get__ (no __set__) is a non-data
    # descriptor: once the instance's own __dict__ has the attribute
    # (set directly, bypassing the descriptor), that value wins.
    code = """
class Lazy:
    def __get__(obj, objtype=null):
        if obj is null:
            return self
        return "computed"

class Widget:
    x = Lazy()

w = Widget()
before = w.x
w.__dict__["x"] = "overridden"
after = w.x
"""
    interp = run_code(code)
    assert interp.env.get("before") == "computed"
    assert interp.env.get("after") == "overridden"


def test_plain_class_attribute_without_descriptor_methods_unaffected():
    # A plain ELInstance used as a class attribute, with no __get__ at
    # all, must still just be returned as-is (not mistaken for a
    # descriptor) - this is the existing/already-tested "class-level
    # default value shared across instances" pattern.
    code = """
class Config:
    def __init__(v):
        self.v = v

class Widget:
    shared = Config(1)

w1 = Widget()
w2 = Widget()
result = w1.shared is w2.shared
"""
    interp = run_code(code)
    assert interp.env.get("result") is True


def test_set_name_dispatched_on_class_creation():
    """A descriptor defining __set_name__ must be told its own attribute
    name and owning class right after the class body finishes executing
    (Python's descriptor protocol) - previously __set_name__ was never
    dispatched at all, so a descriptor had no way to learn which name it
    was bound to.
    """
    code = """
class Field:
    def __set_name__(owner, name):
        self.name = name
        self.owner_name = owner.__name__
    def __get__(obj, objtype=null):
        if obj is null:
            return self
        return obj.__dict__.get(self.name)
    def __set__(obj, value):
        obj.__dict__[self.name] = value

class Model:
    x = Field()
    y = Field()

m = Model()
m.x = 10
m.y = 20
result = [m.x, m.y, Model.x.name, Model.y.name, Model.x.owner_name]
"""
    interp = run_code(code)
    assert interp.env.get("result") == [10, 20, "x", "y", "Model"]
