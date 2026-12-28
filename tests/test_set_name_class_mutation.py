"""Regression tests: a descriptor's ``__set_name__`` may mutate its owning
class.

CPython invokes ``__set_name__`` after the class object exists, so the hook
can freely set attributes on ``owner`` (registering itself, caching
metadata, etc.). EL used to iterate the live ``attrs`` dict while calling
the hook, so any hook that assigned a new class attribute raised
``RuntimeError: dictionary changed size during iteration``. The hook is now
called over a snapshot of the class-body attributes, matching CPython: names
added during ``__set_name__`` are not themselves passed to ``__set_name__``.
"""
import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(textwrap.dedent(code)).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_set_name_assigns_attribute_on_owner():
    interp = run_code("""
class Field:
    def __set_name__(owner, name):
        self.name = name
        owner.last_field = name
    def __get__(obj, objtype=null):
        if obj is null:
            return self
        return obj.__dict__.get(self.name)

class Model:
    x = Field()

res = [Model.last_field, Model.x.name]
""")
    assert interp.env.get("res") == ["x", "x"]


def test_set_name_mutating_owner_does_not_break_iteration():
    interp = run_code("""
class Field:
    def __set_name__(owner, name):
        self.name = name
        owner.registered = getattr(owner, "registered", []) + [name]

class Model:
    a = Field()
    b = Field()
    c = Field()

res = Model.registered
""")
    assert interp.env.get("res") == ["a", "b", "c"]


def test_attribute_added_by_set_name_is_not_itself_set_name_called():
    interp = run_code("""
calls = []

class Field:
    def __init__(label):
        self.label = label
    def __set_name__(owner, name):
        calls.append(name)
        if name == "a" and self.label == "outer":
            owner.b = Field("inner")

class Model:
    a = Field("outer")

res = [calls, Model.b.label]
""")
    # Snapshot semantics: only the descriptors present in the class body get
    # __set_name__ invoked, exactly like CPython.
    assert interp.env.get("res") == [["a"], "inner"]
