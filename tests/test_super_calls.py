"""Tests for super() resolving the current class correctly, including
inside __init__ (which used to fail: super() inside __init__ couldn't
determine which class in the MRO it was called from, since ELClass's
constructor never tracked where __init__ was actually defined when
binding it)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_super_init_two_levels():
    env = run("""
class A:
    def __init__():
        self.x = 1
class B(A):
    def __init__():
        super().__init__()
        self.y = 2
b = B()
r = [b.x, b.y]
""")
    assert env["r"] == [1, 2]


def test_super_init_three_levels():
    env = run("""
class A:
    def __init__():
        self.x = 1
class B(A):
    def __init__():
        super().__init__()
        self.y = 2
class C(B):
    def __init__():
        super().__init__()
        self.z = 3
c = C()
r = [c.x, c.y, c.z]
""")
    assert env["r"] == [1, 2, 3]


def test_plain_init_without_super_still_works():
    env = run("""
class N:
    def __init__(v):
        self.v = v
n = N(5)
r = n.v
""")
    assert env["r"] == 5


def test_super_in_regular_method():
    env = run("""
class A:
    def greet():
        return "A"
class B(A):
    def greet():
        return super().greet() + "B"
b = B()
r = b.greet()
""")
    assert env["r"] == "AB"


def test_super_in_regular_method_three_levels():
    env = run("""
class A:
    def greet():
        return "A"
class B(A):
    def greet():
        return super().greet() + "B"
class C(B):
    def greet():
        return super().greet() + "C"
c = C()
r = c.greet()
""")
    assert env["r"] == "ABC"


def test_super_init_with_args_passthrough():
    env = run("""
class A:
    def __init__(v):
        self.v = v
class B(A):
    def __init__(v, extra):
        super().__init__(v)
        self.extra = extra
b = B(1, 2)
r = [b.v, b.extra]
""")
    assert env["r"] == [1, 2]


def test_super_in_classmethod():
    env = run("""
class A:
    @classmethod
    def make():
        return cls.__name__
class B(A):
    @classmethod
    def make():
        return super().make() + "!"
r = B.make()
""")
    assert env["r"] == "B!"


def test_super_in_classmethod_three_levels():
    env = run("""
class A:
    @classmethod
    def make():
        return "A"
class B(A):
    @classmethod
    def make():
        return super().make() + "B"
class C(B):
    @classmethod
    def make():
        return super().make() + "C"
r = C.make()
""")
    assert env["r"] == "ABC"


def test_super_property_getter_dispatches_correctly():
    env = run("""
class A:
    @property
    def val():
        return 10
class B(A):
    @property
    def val():
        return super().val + 5
b = B()
r = b.val
""")
    assert env["r"] == 15


def test_super_cooperative_multiple_inheritance_mixin():
    # Regression: ELSuper.get_attr only walked current_class's own
    # single-parent `.base` chain, never the instance's actual runtime
    # class MRO - breaking cooperative super() calls through a mixin
    # that isn't current_class's direct ancestor.
    env = run("""
class Base:
    def method():
        return "base"
class Mixin:
    def method():
        return super().method() + "-mixin"
class Combo(Mixin, Base):
    def method():
        return super().method() + "-combo"
c = Combo()
r = c.method()
""")
    assert env['r'] == "base-mixin-combo"


def test_super_diamond_inheritance_cooperative_chain():
    env = run("""
class A:
    def greet():
        return "A"
class B(A):
    def greet():
        return super().greet() + "B"
class C(A):
    def greet():
        return super().greet() + "C"
class D(B, C):
    def greet():
        return super().greet() + "D"
d = D()
r = d.greet()
""")
    assert env['r'] == "ACBD"


def test_super_init_falls_through_to_object_at_end_of_mro(capsys):
    """Cooperative __init__ chains (common for mixins with no common
    explicit base) call super().__init__(**kwargs) all the way through
    to the end of the MRO - previously this raised "Attribute
    '__init__' not found in super of 'B'", since nothing modeled the
    implicit `object` base's own no-op __init__ that real Python
    silently falls through to.
    """
    run("""
class A:
    def __init__(**kwargs):
        print("A init")
        super().__init__(**kwargs)

class B:
    def __init__(**kwargs):
        print("B init")
        super().__init__(**kwargs)

class C(A, B):
    def __init__(**kwargs):
        print("C init")
        super().__init__(**kwargs)

C()
""")
    assert capsys.readouterr().out.strip().splitlines() == ["C init", "A init", "B init"]


def test_super_dunder_fallbacks_to_object_defaults():
    """super().__repr__()/__eq__()/__hash__() etc inside a method that
    overrides one of these but still wants the base behavior previously
    raised "Attribute '__repr__' not found in super of 'Foo'" - only
    __init__/__new__ had an implicit `object`-base fallback (added
    earlier this session), not object's other default dunders.
    """
    env = run("""
class Foo:
    def show_repr():
        return super().__repr__()
    def show_str():
        return super().__str__()
    def eq_to(other):
        return super().__eq__(other)
    def ne_to(other):
        return super().__ne__(other)
    def get_hash():
        return super().__hash__()

f1 = Foo()
f2 = Foo()
r_repr = "Foo object at" in f1.show_repr()
r_str = "Foo object at" in f1.show_str()
r_eq_self = f1.eq_to(f1)
r_eq_other = f1.eq_to(f2)
r_ne_other = f1.ne_to(f2)
r_hash_is_int = isinstance(f1.get_hash(), int)
r_hash_matches_builtin = f1.get_hash() == hash(f1)
""")
    assert env['r_repr'] is True
    assert env['r_str'] is True
    assert env['r_eq_self'] is True
    assert env['r_eq_other'] is False
    assert env['r_ne_other'] is True
    assert env['r_hash_is_int'] is True
    assert env['r_hash_matches_builtin'] is True
