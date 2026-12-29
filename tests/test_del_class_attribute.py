"""`del C.x` (and delattr(C, 'x')) on EL classes.

ELClass is a Python dataclass with a __dict__, so `_del_attr` fell into
the generic Python delattr() branch and tried to delete a Python attribute
named x from the ELClass object - always failing with "Attribute 'x' not
found". Deleting should remove the entry from the class's attrs table
(and, like CPython, only attributes defined directly on the class).
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_del_class_attribute():
    env = run("""
class C:
    x = 1
del C.x
r = hasattr(C, "x")
""")
    assert env["r"] is False


def test_del_class_method():
    env = run("""
class C:
    def f(): return 1
del C.f
r = hasattr(C, "f")
""")
    assert env["r"] is False


def test_del_class_attribute_missing_raises_attribute_error():
    env = run("""
class C: pass
try:
    del C.nope
except AttributeError:
    r = "AttributeError"
""")
    assert env["r"] == "AttributeError"


def test_delattr_builtin_on_class():
    env = run("""
class C:
    x = 1
delattr(C, "x")
r = hasattr(C, "x")
""")
    assert env["r"] is False


def test_del_inherited_class_attribute_raises():
    # CPython only deletes attributes defined directly on the class;
    # an inherited attribute lookup fails with AttributeError.
    env = run("""
class A:
    x = 1
class B(A): pass
try:
    del B.x
except AttributeError:
    r = "AttributeError"
""")
    assert env["r"] == "AttributeError"


def test_class_attribute_can_be_reset_after_del():
    env = run("""
class C:
    x = 1
del C.x
C.x = 5
r = C().x
""")
    assert env["r"] == 5


def test_instance_del_attribute_still_works():
    env = run("""
class C:
    def __init__(): self.x = 1
c = C()
del c.x
r = hasattr(c, "x")
""")
    assert env["r"] is False
