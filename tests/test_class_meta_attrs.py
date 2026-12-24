from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


def test_class_repr_matches_python_convention():
    interp = run("""
class Foo:
    pass
r = repr(Foo)
""")
    assert interp.env.get('r') == "<class 'Foo'>"


def test_mro_attribute():
    interp = run("""
class A:
    pass
class B(A):
    pass
class C(B):
    pass
names = [c.__name__ for c in C.__mro__]
""")
    assert interp.env.get('names') == ['C', 'B', 'A']


def test_mro_attribute_multiple_inheritance():
    interp = run("""
class Mixin1:
    pass
class Mixin2:
    pass
class Combo(Mixin1, Mixin2):
    pass
names = [c.__name__ for c in Combo.__mro__]
""")
    assert interp.env.get('names') == ['Combo', 'Mixin1', 'Mixin2']


def test_bases_attribute():
    interp = run("""
class A:
    pass
class B:
    pass
class C(A, B):
    pass
names = [c.__name__ for c in C.__bases__]
""")
    assert interp.env.get('names') == ['A', 'B']


def test_init_subclass_called_on_subclassing():
    interp = run("""
events = []
class Base:
    def __init_subclass__():
        events.append(cls.__name__)

class Derived(Base):
    pass

class Derived2(Base):
    pass
""")
    assert interp.env.get('events') == ['Derived', 'Derived2']


def test_init_subclass_not_called_for_base_class_itself():
    interp = run("""
events = []
class Base:
    def __init_subclass__():
        events.append(cls.__name__)
""")
    assert interp.env.get('events') == []


def test_init_subclass_inherited_through_multiple_levels():
    interp = run("""
events = []
class A:
    def __init_subclass__():
        events.append(cls.__name__)
class B(A):
    pass
class C(B):
    pass
""")
    assert interp.env.get('events') == ['B', 'C']
