"""Tests for repr() builtin and __repr__ dispatch."""
from __future__ import annotations
import io
import sys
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


def run_output(code: str) -> str:
    buf = io.StringIO()
    old = sys.stdout
    sys.stdout = buf
    try:
        run(code)
    finally:
        sys.stdout = old
    return buf.getvalue()


def test_repr_int():
    assert run_expr("repr(42)") == "42"


def test_repr_float():
    assert run_expr("repr(3.14)") == "3.14"


def test_repr_string():
    assert run_expr("repr('hello')") == "'hello'"


def test_repr_bool():
    assert run_expr("repr(true)") == "True"


def test_repr_none():
    assert run_expr("repr(null)") == "None"


def test_repr_list():
    assert run_expr("repr([1, 2, 3])") == "[1, 2, 3]"


def test_repr_dict():
    assert run_expr("repr({'a': 1})") == "{'a': 1}"


def test_repr_instance_default():
    """ELInstance with no __repr__ falls back to <ClassName object at 0x...>."""
    env = run("""
class Foo:
    def __init__():
        pass
x = Foo()
result = repr(x)
""")
    r = env["result"]
    assert isinstance(r, str)
    assert r.startswith("<Foo object")


def test_repr_instance_custom():
    """ELInstance with __repr__ calls it."""
    env = run("""
class Point:
    def __init__(x, y):
        self.x = x
        self.y = y
    def __repr__():
        return 'Point(' + str(self.x) + ', ' + str(self.y) + ')'
p = Point(3, 4)
result = repr(p)
""")
    assert env["result"] == "Point(3, 4)"


def test_repr_class_object():
    """repr() on an EL class mentions the class name."""
    env = run("""
class Dog:
    def __init__():
        pass
result = repr(Dog)
""")
    assert "Dog" in env["result"]


def test_repr_subclass_custom():
    """__repr__ in subclass is used over base."""
    env = run("""
class Base:
    def __repr__():
        return 'Base()'
class Child(Base):
    def __repr__():
        return 'Child()'
c = Child()
result = repr(c)
""")
    assert env["result"] == "Child()"


def test_repr_subclass_inherits():
    """__repr__ inherited from base when not overridden."""
    env = run("""
class Base:
    def __repr__():
        return 'base-repr'
class Child(Base):
    def __init__():
        pass
c = Child()
result = repr(c)
""")
    assert env["result"] == "base-repr"


def test_repr_return_type():
    """repr() returns a Python str."""
    r = run_expr("repr(123)")
    assert isinstance(r, str)


def test_repr_in_print():
    """repr() value is printable."""
    out = run_output("print(repr('hi'))")
    assert out.strip() == "'hi'"


def test_percent_format_s_uses_str_dunder():
    # Regression test: "%s" % obj (Python-level str()) preferred the
    # EL class's __repr__ because ELInstance.__str__ was aliased to
    # __repr__ - so "%s" produced the repr text instead of __str__.
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser
    code = """
class V:
    def __str__():
        return "S"
    def __repr__():
        return "R"
v = V()
r1 = "%s" % v
r2 = "%r" % v
r3 = "%s" % [v]
r4 = "{}".format(v)
r5 = f"{v}"
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("r1") == "S"
    assert interp.env.get("r2") == "R"
    assert interp.env.get("r3") == "[R]"
    assert interp.env.get("r4") == "S"
    assert interp.env.get("r5") == "S"
