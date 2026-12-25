"""Regression test: `cls.__new__(cls)` - the standard way to allocate
an instance without running __init__ (e.g. for custom deserialization)
- crashed with "super() called outside of a method" whenever __new__'s
body called a bare super(). __new__ is implicitly classmethod-like
(receiver is `cls`, not `self`), matching the binding
ELClass.__call__'s own constructor protocol already gives it, but
__new__ accessed as a plain attribute (not via `SomeClass(...)`) fell
through to an unbound Function, leaving `cls` undefined in its body.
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


def test_direct_new_call_with_super_inside():
    interp = run_code("""
class A:
    def __new__(*args, **kwargs):
        return super().__new__(cls)

class B(A):
    def __init__(x):
        self.x = x

obj = B.__new__(B)
result = type(obj).__name__
has_x = hasattr(obj, "x")
""")
    assert interp.env.values["result"] == "B"
    assert interp.env.values["has_x"] is False


def test_classmethod_style_json_factory_using_direct_new():
    interp = run_code("""
class Base:
    def __new__(*args, **kwargs):
        return super().__new__(cls)
    @classmethod
    def from_dict(data):
        obj = cls.__new__(cls)
        for k, v in data.items():
            setattr(obj, k, v)
        return obj

class Config(Base):
    def __init__(name, value):
        self.name = name
        self.value = value

c = Config.from_dict({"name": "x", "value": 42})
result = (c.name, c.value, type(c).__name__)
""")
    assert interp.env.values["result"] == ("x", 42, "Config")
