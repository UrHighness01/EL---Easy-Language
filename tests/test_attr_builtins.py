"""Tests for hasattr(), getattr(), setattr(), delattr() in EL."""
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def run_expr(expr: str):
    return run(f"__result__ = {expr}")["__result__"]


# ── hasattr ───────────────────────────────────────────────────────────────────

def test_hasattr_instance_true():
    env = run("""
class Dog:
    def __init__(name):
        self.name = name

d = Dog("Rex")
result = hasattr(d, "name")
""")
    assert env["result"] is True


def test_hasattr_instance_false():
    env = run("""
class Dog:
    def __init__(name):
        self.name = name

d = Dog("Rex")
result = hasattr(d, "age")
""")
    assert env["result"] is False


def test_hasattr_method():
    env = run("""
class Dog:
    def bark():
        return "woof"

d = Dog()
result = hasattr(d, "bark")
""")
    assert env["result"] is True


def test_hasattr_false_on_plain_python_object():
    v = run_expr('hasattr(42, "nonexistent")')
    assert v is False


# ── getattr ───────────────────────────────────────────────────────────────────

def test_getattr_instance():
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(3, 4)
px = getattr(p, "x")
""")
    assert env["px"] == 3


def test_getattr_default_when_missing():
    env = run("""
class Foo:
    pass

f = Foo()
val = getattr(f, "missing", 42)
""")
    assert env["val"] == 42


def test_getattr_no_default_missing_raises():
    with pytest.raises(Exception):
        run("""
class Foo:
    pass

f = Foo()
val = getattr(f, "missing")
""")


def test_getattr_method():
    env = run("""
class Greeter:
    def greet():
        return "hello"

g = Greeter()
fn = getattr(g, "greet")
result = fn()
""")
    assert env["result"] == "hello"


def test_getattr_dynamic_name():
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(10, 20)
attr = "y"
val = getattr(p, attr)
""")
    assert env["val"] == 20


# ── setattr ───────────────────────────────────────────────────────────────────

def test_setattr_instance():
    env = run("""
class Box:
    def __init__(v):
        self.value = v

b = Box(1)
setattr(b, "value", 99)
result = b.value
""")
    assert env["result"] == 99


def test_setattr_new_attribute():
    env = run("""
class Obj:
    pass

o = Obj()
setattr(o, "color", "blue")
result = o.color
""")
    assert env["result"] == "blue"


def test_setattr_dynamic_name():
    env = run("""
class Config:
    pass

c = Config()
key = "timeout"
setattr(c, key, 30)
result = c.timeout
""")
    assert env["result"] == 30


# ── delattr ───────────────────────────────────────────────────────────────────

def test_delattr_instance():
    env = run("""
class Thing:
    def __init__():
        self.x = 1
        self.y = 2

t = Thing()
delattr(t, "x")
result = hasattr(t, "x")
""")
    assert env["result"] is False


def test_delattr_missing_raises():
    with pytest.raises(Exception):
        run("""
class Thing:
    pass

t = Thing()
delattr(t, "nonexistent")
""")


# ── combined use ──────────────────────────────────────────────────────────────

def test_getattr_setattr_roundtrip():
    env = run("""
class Counter:
    def __init__():
        self.count = 0

c = Counter()
setattr(c, "count", getattr(c, "count") + 1)
result = c.count
""")
    assert env["result"] == 1


def test_hasattr_getattr_pattern():
    env = run("""
class Config:
    def __init__():
        self.debug = true

cfg = Config()
if hasattr(cfg, "debug"):
    val = getattr(cfg, "debug")
else:
    val = false
""")
    assert env["val"] is True


def test_getattr_returns_correct_value():
    env = run("""
class Person:
    def __init__(name, age):
        self.name = name
        self.age = age

p = Person("Alice", 30)
n = getattr(p, "name")
a = getattr(p, "age")
""")
    assert env["n"] == "Alice"
    assert env["a"] == 30


def test_getattr_hasattr_dispatch_getattr_dunder():
    # Regression test: getattr()/hasattr() bypassed an EL class's
    # __getattr__ fallback entirely (unlike obj.attr access), so
    # hasattr returned False and getattr failed even though obj.x worked.
    env = run("""
class Dyn:
    def __getattr__(name):
        if name == "ok":
            return "yes"
        raise AttributeError("no attr " + name)

d = Dyn()
v = getattr(d, "ok")
h_ok = hasattr(d, "ok")
h_no = hasattr(d, "nope")
""")
    assert env["v"] == "yes"
    assert env["h_ok"] is True
    assert env["h_no"] is False


def test_getattr_missing_raises_attribute_error():
    env = run("""
class Foo:
    pass
f = Foo()
caught = false
try:
    getattr(f, "missing")
except AttributeError:
    caught = true
""")
    assert env["caught"] is True


def test_delattr_dispatch_delattr_dunder():
    env = run("""
class D:
    def __delattr__(name):
        object.__setattr__(self, "del:" + name, true)

d = D()
delattr(d, "y")
ok = hasattr(d, "del:y")
""")
    assert env["ok"] is True


def test_getattr_hasattr_dispatch_getattribute_dunder():
    # Regression test: getattr()/hasattr() skipped an EL class's
    # __getattribute__ override (normal obj.attr access dispatched it),
    # so getattr(d, "real") returned the raw field instead of the
    # intercepted value.
    env = run("""
class Dyn:
    def __init__():
        self.real = 1
    def __getattribute__(name):
        if name == "real":
            return "intercepted"
        return object.__getattribute__(self, name)

d = Dyn()
a = d.real
b = getattr(d, "real")
h = hasattr(d, "real")
""")
    assert env["a"] == "intercepted"
    assert env["b"] == "intercepted"
    assert env["h"] is True


def test_getattr_invokes_property_getter():
    # Regression test: ELInstance.get_attr() is lazy for properties -
    # it only resolves which descriptor applies, returning an internal
    # _PropertyAccessor marker rather than invoking the getter (actual
    # invocation is normally done by the caller, e.g. eval_expr's
    # `obj.attr` handling). getattr()/hasattr() skipped that step
    # entirely, so getattr(obj, "prop") returned the raw internal
    # marker object itself instead of the property's actual value.
    env = run("""
class Foo:
    @property
    def val():
        return 42

f = Foo()
direct = f.val
via_getattr = getattr(f, "val")
""")
    assert env["direct"] == 42
    assert env["via_getattr"] == 42


def test_hasattr_and_getattr_propagate_non_attribute_error_from_property():
    # Regression test, same root cause: since the getter was never
    # actually invoked, an exception it raised could never surface
    # through hasattr()/getattr() either - hasattr(obj, "prop") just
    # returned True unconditionally (the lookup for which descriptor
    # applies never raises), and getattr(obj, "prop") returned the
    # inert marker object with no error at all. Real Python's
    # hasattr()/getattr() both actually invoke the getter, so a
    # non-AttributeError it raises (e.g. ValueError) must propagate
    # through both, not be swallowed.
    env = run("""
class Risky:
    @property
    def bad():
        raise ValueError("boom")

r = Risky()
caught_hasattr = ""
try:
    hasattr(r, "bad")
except ValueError as e:
    caught_hasattr = str(e)

caught_getattr = ""
try:
    getattr(r, "bad")
except ValueError as e:
    caught_getattr = str(e)
""")
    assert env["caught_hasattr"] == "boom"
    assert env["caught_getattr"] == "boom"


def test_vars_on_class_returns_class_namespace():
    # Regression test: vars(SomeClass) fell through to Python's own
    # hasattr(x, '__dict__')/dict(x.__dict__) branch, returning
    # ELClass's own Python dataclass fields (name/base/attrs/
    # extra_bases) instead of the EL class's actual namespace.
    env = run("""
class Foo:
    x = 1
    def method():
        pass

v = vars(Foo)
has_x = "x" in v
has_method = "method" in v
has_dataclass_fields = "attrs" in v or "extra_bases" in v
""")
    assert env["has_x"] is True
    assert env["has_method"] is True
    assert env["has_dataclass_fields"] is False


def test_setattr_invokes_property_setter():
    # Regression test: ELInstance.set_attr() (used directly by
    # setattr()) doesn't know about EL's own property-setter protocol
    # at all - that logic lives separately in the interpreter's own
    # attribute-assignment handling for normal `obj.attr = value`
    # syntax. setattr(obj, "prop", value) always wrote straight into
    # the instance's own fields dict, bypassing any property setter
    # entirely.
    env = run("""
class Foo:
    def __init__():
        self._x = 0
    @property
    def x():
        return self._x
    @x.setter
    def x(v):
        self._x = v * 2

f = Foo()
setattr(f, "x", 5)
result = f.x
""")
    assert env["result"] == 10


def test_delattr_invokes_property_deleter():
    # Same root cause, delete side: delattr() only ever checked
    # __delattr__ then fell straight to deleting the raw field,
    # bypassing any property deleter and raising "Attribute not
    # found" for a property-only attribute with no same-named field.
    env = run("""
log = []

class Bar:
    @property
    def y():
        return 1
    @y.deleter
    def y():
        log.append("deleted")

b = Bar()
delattr(b, "y")
""")
    assert env["log"] == ["deleted"]


# ── attribute name / arity validation ────────────────────────────────────────

def test_getattr_and_hasattr_non_string_name_raise_type_error():
    # CPython requires attribute names to be str. Previously these used
    # str(args[1]), silently turning getattr(obj, 0) into a lookup of
    # attribute "0" and hasattr(obj, 0) into False.
    for code in (
        '__result__ = getattr([1, 2], 0)',
        '__result__ = getattr([1, 2], 0, "default")',
        '__result__ = hasattr([1, 2], 0)',
    ):
        with pytest.raises(TypeError):
            run(code)


def test_setattr_and_delattr_non_string_name_raise_type_error():
    with pytest.raises(TypeError):
        run("""
class Foo:
    x = 1
f = Foo()
setattr(f, 2, 3)
""")
    with pytest.raises(TypeError):
        run("""
class Foo:
    x = 1
f = Foo()
delattr(f, 1)
""")


def test_getattr_name_from_el_instance_str_rejected():
    # An EL instance with __str__ used to be stringified into the
    # attribute name; CPython rejects non-str objects outright.
    with pytest.raises(TypeError):
        run("""
class Name:
    def __str__():
        return "append"

__result__ = getattr([1, 2], Name())
""")


def test_attr_builtins_reject_extra_and_keyword_arguments():
    for code in (
        '__result__ = getattr([1, 2], "append", 1, 2)',
        '__result__ = hasattr([1, 2], "append", 1)',
        '__result__ = getattr([1, 2], "missing", default=1)',
    ):
        with pytest.raises(TypeError):
            run(code)
    with pytest.raises(TypeError):
        run("""
class Foo:
    x = 1
f = Foo()
setattr(f, "y", 2, 3)
""")
    with pytest.raises(TypeError):
        run("""
class Foo:
    x = 1
f = Foo()
delattr(f, "x", 1)
""")


def test_object_attr_helpers_reject_non_string_name():
    # object.__getattribute__/__setattr__/__delattr__ must likewise
    # require str names instead of stringifying the given value.
    for expr in (
        'object.__getattribute__(f, 120)',
        'object.__setattr__(f, 121, 3)',
        'object.__delattr__(f, 120)',
    ):
        env = run(f"""
class Foo:
    x = 1
f = Foo()
try:
    {expr}
    result = "no error"
except TypeError:
    result = "caught"
""")
        assert env["result"] == "caught"
