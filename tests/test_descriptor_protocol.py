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


def test_custom_setattr_overrides_property_setter_protocol():
    """A class-defined __setattr__ previously never ran when the
    assigned name matched an existing @property, since the property-
    setter check in _assign_attr ran unconditionally before ever
    consulting ELInstance.set_attr (which is where __setattr__
    dispatch actually happens) - so `obj.some_property = x` raised
    "property 'some_property' has no setter" instead of invoking the
    user's own __setattr__ override, exactly backwards from Python
    (obj.attr = value always calls type(obj).__setattr__ first).
    """
    interp = run_code("""
class Immutable:
    def __init__(v):
        object.__setattr__(self, "_v", v)
    def __setattr__(name, value):
        raise AttributeError("can't set attribute '" + name + "'")
    @property
    def v():
        return self._v

im = Immutable(5)
initial = im.v
caught = ""
try:
    im.v = 10
except AttributeError as e:
    caught = str(e)
""")
    assert interp.env.get('initial') == 5
    assert interp.env.get('caught') == "can't set attribute 'v'"



def test_property_descriptor_repr_matches_python_not_internal_class_name():
    """Accessing a property via the class itself (not an instance)
    returns the raw property descriptor object, matching real Python's
    property.__get__(None, owner) protocol - but that object previously
    repr'd as EL's own internal wrapper class name ("<el.builtins.
    PropertyDescriptor object at 0x...>") instead of Python's "<property
    object at 0x...>".
    """
    interp = run_code("""
class Foo:
    @property
    def prop():
        return 5

r = repr(Foo.prop)
""")
    r = interp.env.get('r')
    assert r.startswith("<property object at 0x")
    assert "PropertyDescriptor" not in r


def test_generic_descriptor_delete_dispatch():
    # Regression test: `del obj.attr` only checked for EL's own
    # property-descriptor wrapper's fdel - a hand-written descriptor
    # class defining __delete__ (not property-based) was invisible to
    # `del`, falling through to "Attribute not found on instance"
    # instead of calling __delete__.
    interp = run_code("""
log = []

class Managed:
    def __delete__(obj):
        log.append(obj.name)

class Widget:
    attr = Managed()
    def __init__(name):
        self.name = name

w = Widget("w1")
del w.attr
""")
    assert interp.env.get('log') == ["w1"]


def test_generic_descriptor_get_invoked_at_class_level_access():
    # Regression test: `Owner.d` (accessing a descriptor through the
    # class itself, not an instance) only invoked __get__ for EL's own
    # PropertyDescriptor (correctly returning itself unevaluated,
    # matching real Python's property.__get__(None, owner) behavior) -
    # a hand-written descriptor class defining its own __get__ was
    # never invoked at all at class-level access, returning the raw,
    # uninvoked descriptor instance instead of whatever __get__(None,
    # owner) computes.
    interp = run_code("""
class Desc:
    def __get__(obj, objtype=null):
        if obj is null:
            return "class-level"
        return "instance-level"

class Owner:
    d = Desc()

r_class = Owner.d
r_instance = Owner().d
""")
    assert interp.env.get('r_class') == "class-level"
    assert interp.env.get('r_instance') == "instance-level"
