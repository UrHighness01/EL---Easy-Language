"""Tests for pure EL abc module (abc.el)."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_concrete_subclass_instantiates_and_works(monkeypatch):
    env = run("""
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area():
        pass

class Circle(Shape):
    def __init__(r):
        self.r = r
    def area():
        return self.r * self.r

c = Circle(3)
result = c.area()
""", monkeypatch)
    assert env['result'] == 9


def test_abstract_class_cannot_be_instantiated_directly(monkeypatch):
    with pytest.raises(Exception) as exc_info:
        run("""
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area():
        pass

s = Shape()
""", monkeypatch)
    assert "abstract" in str(exc_info.value).lower()


def test_incomplete_subclass_cannot_be_instantiated(monkeypatch):
    with pytest.raises(Exception) as exc_info:
        run("""
from abc import ABC, abstractmethod

class Shape(ABC):
    @abstractmethod
    def area():
        pass
    @abstractmethod
    def perimeter():
        pass

class HalfDone(Shape):
    def area():
        return 0

h = HalfDone()
""", monkeypatch)
    assert "abstract" in str(exc_info.value).lower()
