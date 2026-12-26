"""Tests for the collections.abc stdlib submodule (el/stdlib/collections/abc.py).

Regression coverage: 'import collections.abc' always failed (no such
submodule existed at all).
"""
from __future__ import annotations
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


def test_sequence_isinstance():
    env = run("""
import collections.abc
r = isinstance([1, 2], collections.abc.Sequence)
""")
    assert env["r"] is True


def test_mapping_isinstance():
    env = run("""
import collections.abc
r = isinstance({}, collections.abc.Mapping)
""")
    assert env["r"] is True


def test_iterable_isinstance_false_for_int():
    env = run("""
import collections.abc
r = isinstance(5, collections.abc.Iterable)
""")
    assert env["r"] is False


def test_structural_isinstance_for_el_class_defining_dunder():
    # Regression test: collections.abc's ABCs (Sized, Iterable, ...)
    # use structural __subclasshook__ checks against real Python
    # attributes - an ELInstance's EL-level methods live in its
    # class's .attrs, not real Python attributes, so a class defining
    # e.g. __len__/__iter__ never matched isinstance()/issubclass()
    # against Sized/Iterable/Collection/etc. at all.
    env = run("""
import collections.abc

class MyColl:
    def __len__():
        return 3
    def __iter__():
        return iter([1, 2, 3])
    def __contains__(item):
        return item in [1, 2, 3]

c = MyColl()
is_sized = isinstance(c, collections.abc.Sized)
is_iterable = isinstance(c, collections.abc.Iterable)
is_collection = isinstance(c, collections.abc.Collection)
sub_sized = issubclass(MyColl, collections.abc.Sized)

is_hashable_int = isinstance(5, collections.abc.Hashable)
""")
    assert env["is_sized"] is True
    assert env["is_iterable"] is True
    assert env["is_collection"] is True
    assert env["sub_sized"] is True
    assert env["is_hashable_int"] is True


def test_structural_isinstance_false_when_dunder_missing():
    env = run("""
import collections.abc

class NotSized:
    def method():
        return 1

r = isinstance(NotSized(), collections.abc.Sized)
""")
    assert env["r"] is False
