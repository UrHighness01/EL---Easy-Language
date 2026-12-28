"""Regression tests: attribute set/delete dunder priority over descriptors,
and object.__setattr__/object.__delattr__ still running the descriptor
protocol.

CPython always dispatches `obj.attr = v` / `del obj.attr` through
type(obj).__setattr__ / type(obj).__delattr__ first. Only *object's* default
implementations consult properties and data descriptors (`__set__`,
`__delete__`). EL previously:

* ran a property deleter / descriptor `__delete__` *before* a class-defined
  `__delattr__` override in `_del_attr`, so the override was never reached;
* implemented object.__setattr__ and object.__delattr__ as raw field
  reads/writes, bypassing properties and data descriptors entirely - so the
  standard `def __setattr__(self, n, v): object.__setattr__(self, n, v)`
  pattern silently stopped triggering descriptors.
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


def test_custom_delattr_takes_priority_over_descriptor_delete():
    interp = run_code("""
log = []

class Desc:
    def __delete__(obj):
        log.append("desc delete")

class C:
    x = Desc()
    def __delattr__(name):
        log.append("delattr " + name)

c = C()
del c.x
res = log
""")
    # The override replaced object.__delattr__, so only it runs.
    assert interp.env.get("res") == ["delattr x"]


def test_custom_delattr_delegating_to_object_delattr_runs_descriptor_delete():
    interp = run_code("""
log = []

class Desc:
    def __delete__(obj):
        log.append("desc delete")

class C:
    x = Desc()
    def __delattr__(name):
        log.append("delattr " + name)
        object.__delattr__(self, name)

c = C()
del c.x
res = log
""")
    assert interp.env.get("res") == ["delattr x", "desc delete"]


def test_custom_delattr_delegating_to_object_delattr_runs_property_deleter():
    interp = run_code("""
log = []

class C:
    @property
    def v():
        return 1
    @v.deleter
    def v():
        log.append("prop delete")
    def __delattr__(name):
        log.append("delattr " + name)
        object.__delattr__(self, name)

c = C()
del c.v
res = log
""")
    assert interp.env.get("res") == ["delattr v", "prop delete"]


def test_object_setattr_inside_setattr_runs_data_descriptor():
    interp = run_code("""
log = []

class Desc:
    def __get__(obj, objtype=null):
        return getattr(obj, "_x", "none")
    def __set__(obj, value):
        log.append("desc set " + str(value))
        obj._x = value

class C:
    x = Desc()
    def __setattr__(name, value):
        log.append("setattr " + name)
        object.__setattr__(self, name, value)

c = C()
c.x = 5
res = [c.x, log]
""")
    assert interp.env.get("res") == [5, ["setattr x", "desc set 5", "setattr _x"]]


def test_object_setattr_runs_property_setter():
    interp = run_code("""
log = []

class P:
    def __init__():
        object.__setattr__(self, "_v", 1)
    @property
    def v():
        return self._v
    @v.setter
    def v(val):
        log.append("prop set " + str(val))
        object.__setattr__(self, "_v", val)

p = P()
object.__setattr__(p, "v", 9)
res = [p.v, log]
""")
    assert interp.env.get("res") == [9, ["prop set 9"]]


def test_plain_subclass_attr_shadows_base_property_on_delete():
    interp = run_code("""
log = []

class Base:
    @property
    def x():
        return 1
    @x.deleter
    def x():
        log.append("base del")

class Sub(Base):
    x = 5

s = Sub()
s.x = 7
del s.x
res = [log, s.x]
""")
    # Sub's plain attribute shadows Base's property, so deleting the
    # instance attribute must not invoke the base property's deleter.
    assert interp.env.get("res") == [[], 5]


def test_object_setattr_shadows_non_data_descriptor():
    interp = run_code("""
class Desc:
    def __get__(obj, objtype=null):
        return "descriptor"

class N:
    d = Desc()

n = N()
object.__setattr__(n, "d", "instance")
res = n.d
""")
    # A non-data descriptor yields to the instance dict.
    assert interp.env.get("res") == "instance"
