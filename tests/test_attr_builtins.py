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
