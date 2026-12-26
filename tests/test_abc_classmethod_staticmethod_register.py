"""Regression tests:
1. abc.abstractclassmethod/abstractstaticmethod ("Attribute
   'abstractclassmethod' not found") weren't implemented at all,
   despite being real (if deprecated-since-3.3) importable names in
   Python's abc module.
2. ABC.register() ("Attribute 'register' not found") wasn't
   implemented at all - virtual subclass registration, done here via
   the interpreter's existing __subclasshook__ support (the same
   protocol real Python's ABCMeta uses).
3. inspect.ismethod() always returned False for a bound EL method
   (instance method or classmethod accessed via an instance), unlike
   real Python's own bound MethodType.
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


def test_abstractclassmethod_and_staticmethod(capsys):
    code = """
import abc

class MyABC(abc.ABC):
    @abc.abstractclassmethod
    def create():
        pass
    @abc.abstractstaticmethod
    def helper():
        pass

try:
    MyABC()
    print("no error")
except TypeError:
    print("caught")

class Impl(MyABC):
    @classmethod
    def create():
        return "created"
    @staticmethod
    def helper():
        return "helped"

i = Impl()
print(i.create())
print(i.helper())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["caught", "created", "helped"]


def test_abc_register_virtual_subclass(capsys):
    code = """
import abc

class MyABC(abc.ABC):
    pass

class Registered:
    pass

MyABC.register(Registered)
print(isinstance(Registered(), MyABC))
print(isinstance(object(), MyABC))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "False"]


def test_ismethod_recognizes_bound_el_methods(capsys):
    code = """
import inspect

class Impl:
    @classmethod
    def create():
        return 1
    def instance_method():
        return 2

i = Impl()
print(inspect.ismethod(i.create))
print(inspect.ismethod(i.instance_method))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "True"]
