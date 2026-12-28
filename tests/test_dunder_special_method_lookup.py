"""Regression tests: CPython special-method lookup and __getattr__ fallback.

1. Implicit special-method lookup (repr/hash/call/iter/...) consults only
   the type's MRO, never the instance's own attribute dict - assigning
   obj.__repr__ etc. on an instance must not change what repr(obj) uses.
2. __getattr__ is invoked when __getattribute__ raises AttributeError,
   but NOT when __getattribute__ raises another exception type.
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
    return interp.env.values


def test_repr_ignores_instance_level_repr():
    env = run_code("""
class Box:
    def __init__(v):
        self.v = v
    def __repr__():
        return "Box(" + str(self.v) + ")"
b = Box(1)
b.__repr__ = lambda: "instance-repr"
r = repr(b)
inst = b.__repr__()
""")
    assert env["r"] == "Box(1)"
    assert env["inst"] == "instance-repr"


def test_call_ignores_instance_level_call():
    env = run_code("""
class C:
    def __call__():
        return "type-call"
c = C()
c.__call__ = lambda: "instance-call"
r = c()
""")
    assert env["r"] == "type-call"


def test_hash_ignores_instance_level_hash():
    env = run_code("""
class C:
    pass
c = C()
h1 = hash(c)
c.__hash__ = lambda: 999
h2 = hash(c)
""")
    assert env["h1"] == env["h2"]


def test_iter_ignores_instance_level_iter():
    env = run_code("""
class C:
    pass
c = C()
c.__iter__ = lambda: iter([1, 2, 3])
caught = "none"
try:
    x = list(c)
except TypeError:
    caught = "TypeError"
""")
    assert env["caught"] == "TypeError"


def test_getattribute_attribute_error_triggers_getattr():
    env = run_code("""
class A:
    def __getattribute__(name):
        if name == "missing":
            raise AttributeError("nope")
        return object.__getattribute__(self, name)
    def __getattr__(name):
        return "fallback-" + name
a = A()
r1 = a.missing
r2 = getattr(a, "missing")
""")
    assert env["r1"] == "fallback-missing"
    assert env["r2"] == "fallback-missing"


def test_getattribute_non_attribute_error_skips_getattr():
    env = run_code("""
class B:
    def __getattribute__(name):
        if name == "boom":
            raise ValueError("bad")
        return object.__getattribute__(self, name)
    def __getattr__(name):
        return "should-not-be-called"
b = B()
caught = "none"
try:
    x = b.boom
except ValueError:
    caught = "ValueError"
""")
    assert env["caught"] == "ValueError"


def test_with_ignores_instance_level_enter_exit():
    env = run_code("""
class CM:
    def __init__():
        self.events = []
    def __enter__():
        self.events.append("class-enter")
        return "class-val"
    def __exit__(exc):
        self.events.append("class-exit")
        return false
c = CM()
c.__enter__ = lambda: "instance-enter"
c.__exit__ = lambda e: false
with c as v:
    pass
events = c.events
val = v
""")
    assert env["events"] == ["class-enter", "class-exit"]
    assert env["val"] == "class-val"


def test_async_with_ignores_instance_level_aenter_aexit():
    env = run_code("""
class ACM:
    def __init__():
        self.events = []
    async def __aenter__():
        self.events.append("class-aenter")
        return "class-val"
    async def __aexit__(exc_type, exc_val, exc_tb):
        self.events.append("class-aexit")
        return false
c = ACM()
async def inst_aenter():
    return "instance-enter"
async def inst_aexit(exc_type, exc_val, exc_tb):
    return false
c.__aenter__ = inst_aenter
c.__aexit__ = inst_aexit
async with c as v:
    pass
events = c.events
val = v
""")
    assert env["events"] == ["class-aenter", "class-aexit"]
    assert env["val"] == "class-val"


def test_match_args_ignores_instance_level_override():
    env = run_code("""
class P:
    def __init__(x, y):
        self.x = x
        self.y = y
    __match_args__ = ("x",)
p = P(1, 2)
p.__match_args__ = ("y",)
match p:
    case P(v):
        res = v
""")
    assert env["res"] == 1
