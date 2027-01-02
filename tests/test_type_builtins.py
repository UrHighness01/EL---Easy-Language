"""Tests for callable(), isinstance(), issubclass() in EL."""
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


# ── callable() ────────────────────────────────────────────────────────────────

def test_callable_function():
    env = run("""
def greet():
    return "hi"
result = callable(greet)
""")
    assert env["result"] is True


def test_callable_class():
    env = run("""
class Dog:
    pass
result = callable(Dog)
""")
    assert env["result"] is True


def test_callable_instance_no_call():
    env = run("""
class Dog:
    pass
d = Dog()
result = callable(d)
""")
    assert env["result"] is False


def test_callable_instance_with_call():
    env = run("""
class Adder:
    def __call__(x):
        return x + 1

a = Adder()
result = callable(a)
""")
    assert env["result"] is True


def test_callable_int_false():
    assert run_expr("callable(42)") is False


def test_callable_string_false():
    assert run_expr('callable("hello")') is False


def test_callable_lambda_style():
    env = run("""
def fn(x):
    return x * 2
result = callable(fn)
""")
    assert env["result"] is True


# ── isinstance() ──────────────────────────────────────────────────────────────

def test_isinstance_direct_class():
    env = run("""
class Cat:
    pass
c = Cat()
result = isinstance(c, Cat)
""")
    assert env["result"] is True


def test_isinstance_wrong_class():
    env = run("""
class Cat:
    pass
class Dog:
    pass
c = Cat()
result = isinstance(c, Dog)
""")
    assert env["result"] is False


def test_isinstance_subclass():
    env = run("""
class Animal:
    pass
class Dog(Animal):
    pass
d = Dog()
result = isinstance(d, Animal)
""")
    assert env["result"] is True


def test_isinstance_parent_not_child():
    env = run("""
class Animal:
    pass
class Dog(Animal):
    pass
a = Animal()
result = isinstance(a, Dog)
""")
    assert env["result"] is False


def test_isinstance_int():
    assert run_expr("isinstance(42, int)") is True


def test_isinstance_str():
    assert run_expr('isinstance("hi", str)') is True


def test_isinstance_wrong_builtin():
    assert run_expr("isinstance(42, str)") is False


def test_isinstance_tuple_of_types():
    env = run("""
class Cat:
    pass
class Dog:
    pass
c = Cat()
result = isinstance(c, (Cat, Dog))
""")
    assert env["result"] is True


def test_isinstance_tuple_all_wrong():
    env = run("""
class Cat:
    pass
class Dog:
    pass
class Fish:
    pass
f = Fish()
result = isinstance(f, (Cat, Dog))
""")
    assert env["result"] is False


def test_isinstance_deep_inheritance():
    env = run("""
class A:
    pass
class B(A):
    pass
class C(B):
    pass
c = C()
result_a = isinstance(c, A)
result_b = isinstance(c, B)
result_c = isinstance(c, C)
""")
    assert env["result_a"] is True
    assert env["result_b"] is True
    assert env["result_c"] is True


# ── issubclass() ──────────────────────────────────────────────────────────────

def test_issubclass_direct():
    env = run("""
class Animal:
    pass
class Dog(Animal):
    pass
result = issubclass(Dog, Animal)
""")
    assert env["result"] is True


def test_issubclass_same_class():
    env = run("""
class Animal:
    pass
result = issubclass(Animal, Animal)
""")
    assert env["result"] is True


def test_issubclass_false():
    env = run("""
class Cat:
    pass
class Dog:
    pass
result = issubclass(Cat, Dog)
""")
    assert env["result"] is False


def test_issubclass_deep():
    env = run("""
class A:
    pass
class B(A):
    pass
class C(B):
    pass
result = issubclass(C, A)
""")
    assert env["result"] is True


def test_issubclass_tuple():
    env = run("""
class Animal:
    pass
class Pet:
    pass
class Dog(Animal):
    pass
result = issubclass(Dog, (Animal, Pet))
""")
    assert env["result"] is True


def test_issubclass_python_types():
    assert run_expr("issubclass(bool, int)") is True
    assert run_expr("issubclass(int, str)") is False


def test_issubclass_not_class_raises():
    with pytest.raises(Exception):
        run('issubclass(42, int)')


def test_isinstance_with_tuple_type():
    assert run_expr("isinstance((1, 2), tuple)") is True
    assert run_expr("isinstance([1, 2], tuple)") is False


def test_isinstance_with_list_type():
    assert run_expr("isinstance([1, 2], list)") is True


def test_isinstance_with_set_type():
    assert run_expr("isinstance({1, 2}, set)") is True


def test_isinstance_with_frozenset_type():
    assert run_expr("isinstance(frozenset([1, 2]), frozenset)") is True


def test_isinstance_with_bytes_type():
    assert run_expr('isinstance(bytes("x", "utf-8"), bytes)') is True
