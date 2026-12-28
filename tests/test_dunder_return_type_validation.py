"""Return-type validation for dunder bridges that previously coerced or
passed through invalid results instead of raising TypeError like CPython:
__str__/__repr__ via print()/ascii() and the native ELInstance bridge,
__bytes__, __complex__, and __iter__ returning a non-iterator."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)
    return interp.env.values


def test_print_validates_str_return_from_dunder():
    env = run("""
class BadStr:
    def __str__():
        return 5

caught = false
try:
    print(BadStr())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_print_validates_repr_return_from_dunder():
    env = run("""
class BadRepr:
    def __repr__():
        return 5

caught = false
try:
    print(BadRepr())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_ascii_validates_repr_return_from_dunder():
    env = run("""
class BadRepr:
    def __repr__():
        return 5

caught = false
try:
    ascii(BadRepr())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_native_python_str_repr_validate_dunder_returns():
    env = run("""
class BadStr:
    def __str__():
        return 5

class BadRepr:
    def __repr__():
        return 5
""")
    with pytest.raises(TypeError):
        str(env["BadStr"]())
    with pytest.raises(TypeError):
        repr(env["BadRepr"]())
    with pytest.raises(TypeError):
        str(env["BadRepr"]())


def test_bytes_requires_bytes_return_from_dunder():
    env = run("""
class BadBytes:
    def __bytes__():
        return "notbytes"

caught = false
try:
    bytes(BadBytes())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_bytes_valid_return_still_works():
    env = run("""
class GoodBytes:
    def __bytes__():
        return b"ok"

r = bytes(GoodBytes())
""")
    assert env["r"] == b"ok"


def test_complex_requires_complex_return_from_dunder():
    env = run("""
class BadComplex:
    def __complex__():
        return 5

caught = false
try:
    complex(BadComplex())
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_complex_valid_return_still_works():
    env = run("""
class GoodComplex:
    def __complex__():
        return complex(1, 2)

r = complex(GoodComplex())
""")
    assert env["r"] == complex(1, 2)


def test_iter_requires_iterator_return_from_dunder():
    """An EL __iter__ returning a plain list (merely iterable, no
    __next__) must raise TypeError like CPython's iter() instead of
    being re-iterated directly by for/iter()/list()."""
    env = run("""
class BadIter:
    def __iter__():
        return [1, 2]

caught_for = false
try:
    for x in BadIter():
        pass
except TypeError:
    caught_for = true

caught_iter = false
try:
    iter(BadIter())
except TypeError:
    caught_iter = true

caught_list = false
try:
    list(BadIter())
except TypeError:
    caught_list = true
""")
    assert env["caught_for"] is True
    assert env["caught_iter"] is True
    assert env["caught_list"] is True


def test_iter_returning_el_non_iterator_object_raises():
    env = run("""
class NotAnIterator:
    pass

class BadIter:
    def __iter__():
        return NotAnIterator()

caught = false
try:
    for x in BadIter():
        pass
except TypeError:
    caught = true
""")
    assert env["caught"] is True


def test_iter_valid_dunders_still_work():
    env = run("""
class NativeIter:
    def __iter__():
        return iter([1, 2])

class SelfIter:
    def __init__():
        self.i = 0
    def __iter__():
        return self
    def __next__():
        if self.i >= 2:
            raise StopIteration()
        self.i = self.i + 1
        return self.i

class GenIter:
    def __iter__():
        yield 7
        yield 8

r1 = list(NativeIter())
r2 = list(SelfIter())
r3 = list(GenIter())
""")
    assert env["r1"] == [1, 2]
    assert env["r2"] == [1, 2]
    assert env["r3"] == [7, 8]
