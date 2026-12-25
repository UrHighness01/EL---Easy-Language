"""Regression tests for the FFI-backed functools module (el/stdlib/
functools.py, used when EL_PURE_STDLIB is not set - the pure-EL
overlay at el/pure_stdlib/functools.el, which the test suite enables
by default via conftest.py, already had both of these).

1. functools.cached_property/functools.singledispatch were missing
   from the FFI module's __all__ entirely ("Attribute 'cached_property'
   not found").

2. Implementing cached_property by delegating to EL's own global
   cached_property factory exposed a real, general FFI bug: any FFI
   function returning one of EL's own descriptor-wrapper objects
   (PropertyDescriptor/CachedPropertyDescriptor/StaticMethodDescriptor/
   ClassMethodDescriptor) had that return value re-wrapped as a plain
   PythonFunction by python_to_el (since they're all callable) instead
   of staying as the descriptor type itself - making it invisible to
   the interpreter's attribute-access dispatch, which isinstance()-
   checks specifically for those types on a class attribute.
"""
import os

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_ffi_cached_property_caches_after_first_access(monkeypatch):
    interp = run("""
import functools

calls = []

class Foo:
    @functools.cached_property
    def expensive():
        calls.append(1)
        return 42

f = Foo()
a = f.expensive
b = f.expensive
""", monkeypatch)
    assert interp.env.get("a") == 42
    assert interp.env.get("b") == 42
    assert interp.env.get("calls") == [1]


def test_ffi_singledispatch_register_with_explicit_type(monkeypatch):
    interp = run("""
import functools

@functools.singledispatch
def process(x):
    return "default"

@process.register(int)
def _(x):
    return "int:" + str(x)

@process.register(str)
def _(x):
    return "str:" + x

r1 = process(5)
r2 = process("hi")
r3 = process(3.5)
""", monkeypatch)
    assert interp.env.get("r1") == "int:5"
    assert interp.env.get("r2") == "str:hi"
    assert interp.env.get("r3") == "default"


def test_ffi_singledispatch_bare_register_infers_type_from_annotation(monkeypatch):
    interp = run("""
import functools

@functools.singledispatch
def process(x):
    return "default"

@process.register
def _(x: int):
    return "int:" + str(x)

r1 = process(5)
r2 = process("hi")
""", monkeypatch)
    assert interp.env.get("r1") == "int:5"
    assert interp.env.get("r2") == "default"
