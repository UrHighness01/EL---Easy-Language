"""Regression tests:
1. property()/staticmethod()/classmethod() are real Python callables, so a
   plain call like `property(fget)` (not via `@property` decorator syntax)
   fell into the generic `callable(cal)` dispatch branch, which calls
   `cal(*positional)` - but their __call__ uses EL's (interp, args)
   convention, not a plain Python signature, so this raised
   "PropertyDescriptor.__call__() missing 1 required positional argument:
   'args'".
2. A PropertyDescriptor (property()'s return value) never exposed
   __isabstractmethod__ itself (even when wrapping an @abstractmethod-
   decorated getter), so abc.el's ABC.__new__ - which checks
   hasattr(attr, "__isabstractmethod__") on each class attribute - never
   detected an abstract property as abstract at all, silently allowing a
   class with only an abstract *property* to be instantiated.
3. abc.abstractproperty (the deprecated combined helper) wasn't
   implemented at all.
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


def test_property_called_directly_not_as_decorator():
    code = """
def getter():
    return 5

p = property(getter)
"""
    interp = run_code(code)
    assert interp.env.get('p') is not None


def test_abstract_property_enforced():
    code = """
from abc import ABC, abstractmethod

class Base(ABC):
    @property
    @abstractmethod
    def value():
        ...

caught = null
try:
    Base()
except TypeError as e:
    caught = str(e)
"""
    interp = run_code(code)
    caught = interp.env.get('caught')
    assert caught
    assert "value" in caught


def test_staticmethod_and_classmethod_func_attribute():
    # Regression test: staticmethod()/classmethod() only exposed their
    # wrapped function as `.func` - real Python exposes it as
    # `.__func__`, a different, commonly-relied-on name.
    code = """
def f(x):
    return x * 2

s = staticmethod(f)
r1 = s.__func__(5)

c = classmethod(f)
r2 = c.__func__(5)
"""
    interp = run_code(code)
    assert interp.env.get('r1') == 10
    assert interp.env.get('r2') == 10


def test_abstractproperty_helper():
    code = """
from abc import ABC, abstractproperty

class Base(ABC):
    @abstractproperty
    def value():
        ...

class Impl(Base):
    @property
    def value():
        return 42

caught = null
try:
    Base()
except TypeError as e:
    caught = str(e)

i = Impl()
r = i.value
"""
    interp = run_code(code)
    assert interp.env.get('caught') is not None
    assert interp.env.get('r') == 42
