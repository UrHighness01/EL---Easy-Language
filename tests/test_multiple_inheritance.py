"""Tests for multiple inheritance in EL classes."""
from __future__ import annotations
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


# ── Basic multiple inheritance ────────────────────────────────────────────────

def test_mi_inherits_from_two():
    """Class inherits methods from both bases."""
    env = run("""
class A:
    def hello():
        return 'hello from A'

class B:
    def world():
        return 'world from B'

class C(A, B):
    pass

c = C()
h = c.hello()
w = c.world()
""")
    assert env["h"] == "hello from A"
    assert env["w"] == "world from B"


def test_mi_override_first_base():
    """Child class overrides both bases."""
    env = run("""
class A:
    def greet():
        return 'A'

class B:
    def greet():
        return 'B'

class C(A, B):
    def greet():
        return 'C'

c = C()
result = c.greet()
""")
    assert env["result"] == "C"


def test_mi_mro_left_to_right():
    """When both bases have the same method, the left one wins (MRO)."""
    env = run("""
class A:
    def greet():
        return 'A'

class B:
    def greet():
        return 'B'

class C(A, B):
    pass

c = C()
result = c.greet()
""")
    assert env["result"] == "A"


def test_mi_three_bases():
    """Class inherits from three bases."""
    env = run("""
class X:
    def x():
        return 'x'
class Y:
    def y():
        return 'y'
class Z:
    def z():
        return 'z'
class W(X, Y, Z):
    pass

w = W()
a = w.x()
b = w.y()
c = w.z()
""")
    assert env["a"] == "x"
    assert env["b"] == "y"
    assert env["c"] == "z"


def test_mi_isinstance_all_bases():
    """isinstance() returns True for any base class in MRO."""
    env = run("""
class A:
    pass
class B:
    pass
class C(A, B):
    pass

c = C()
ia = isinstance(c, A)
ib = isinstance(c, B)
ic = isinstance(c, C)
""")
    assert env["ia"] is True
    assert env["ib"] is True
    assert env["ic"] is True


def test_mi_init_from_child():
    """__init__ in child class is called (not base __init__)."""
    env = run("""
class A:
    def __init__():
        self.src = 'A'
class B:
    def __init__():
        self.src = 'B'
class C(A, B):
    def __init__(v):
        self.src = v

c = C('child')
result = c.src
""")
    assert env["result"] == "child"


def test_mi_init_from_first_base():
    """If child has no __init__, first base __init__ is used."""
    env = run("""
class A:
    def __init__(v):
        self.val = v
class B:
    def __init__(v):
        self.val = v + 10
class C(A, B):
    pass

c = C(5)
result = c.val
""")
    assert env["result"] == 5  # A wins (left-to-right MRO)


def test_mi_attribute_from_second_base():
    """Attribute defined only in second base is accessible."""
    env = run("""
class A:
    def a_method():
        return 'a'
class B:
    def b_method():
        return 'b'
    b_attr = 42

class C(A, B):
    pass

c = C()
result = c.b_method()
""")
    assert env["result"] == "b"


def test_mi_diamond():
    """Diamond inheritance: D(B, C), B(A), C(A) — A's method accessible."""
    env = run("""
class A:
    def name():
        return 'A'
class B(A):
    pass
class C(A):
    def name():
        return 'C'
class D(B, C):
    pass

d = D()
result = d.name()
""")
    # B first in MRO, B has no name() so searches: B -> A; but C also has name()
    # C3: D -> B -> C -> A -> object; B has no name, so C.name wins before A.name
    assert env["result"] == "C"
