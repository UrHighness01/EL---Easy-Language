"""Regression test: `object()` - commonly used as a unique sentinel
value - raised "Attempted to call non-function". EL's global `object`
is a plain dict of default dunders (used so `class Foo(object):`
works as a no-op base), not an ELClass, so it fell through every
branch of the call dispatch. Calling it now constructs a real Python
object() instance, matching real Python's own identity-only equality
and "no attribute settable" semantics.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_object_call_constructs_distinct_sentinels():
    interp = run("""
a = object()
b = object()
same = a == a
different = a == b
""")
    assert interp.env.get("same") is True
    assert interp.env.get("different") is False


def test_object_instance_rejects_attribute_assignment():
    interp = run("""
o = object()
caught = ""
try:
    o.x = 5
except AttributeError as e:
    caught = str(e)
""")
    assert "object' object has no attribute 'x'" in interp.env.get("caught")


def test_class_foo_object_base_still_works():
    interp = run("""
class Foo(object):
    def __init__(v):
        self.v = v

f = Foo(5)
result = f.v
""")
    assert interp.env.get("result") == 5


def test_object_is_callable_and_prints_as_class():
    # Regression test: `object` itself (not object(), the bare global)
    # reported callable(object) as False (it's a real callable
    # constructor) and printed as its raw internal dunders-to-functions
    # dict repr instead of "<class 'object'>".
    interp = run("""
r_callable = callable(object)
r_str = str(object)
r_repr = repr(object)
""")
    assert interp.env.get("r_callable") is True
    assert interp.env.get("r_str") == "<class 'object'>"
    assert interp.env.get("r_repr") == "<class 'object'>"


def test_isinstance_and_issubclass_against_object():
    # Regression test: isinstance(x, object)/issubclass(cls, object) -
    # True for absolutely everything in real Python - raised
    # "isinstance() arg 2 must be a class or tuple of classes"/
    # "issubclass() arg 1 must be a class" since EL's global `object`
    # is a plain dict, not an ELClass/type/ExceptionClass.
    interp = run("""
class Foo:
    pass

r1 = isinstance(5, object)
r2 = isinstance("x", object)
r3 = isinstance(Foo(), object)
r4 = issubclass(Foo, object)
r5 = issubclass(object, object)
r6 = issubclass(int, object)
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is True
    assert interp.env.get("r3") is True
    assert interp.env.get("r4") is True
    assert interp.env.get("r5") is True
    assert interp.env.get("r6") is True
