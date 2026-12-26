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
    # Matches real Python's type.__mro__, which always ends in `object`
    # even for single-inheritance chains.
    assert interp.env.get('names') == ['C', 'B', 'A', 'object']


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
    assert interp.env.get('names') == ['Combo', 'Mixin1', 'Mixin2', 'object']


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


def test_bases_attribute_defaults_to_object():
    # Regression test: a class with no explicit base returned an empty
    # tuple from __bases__, unlike real Python (`class A: pass` ->
    # A.__bases__ == (object,)) - EL's `object` global is a plain dict,
    # not an ELClass, so it was never implicitly included.
    interp = run("""
class A:
    pass
bases = A.__bases__
count = len(bases)
is_object = bases[0] is object
""")
    assert interp.env.get('count') == 1
    assert interp.env.get('is_object') is True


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


def test_dotted_base_class_name_single_inheritance():
    interp = run("""
import collections
class MyDict(collections.OrderedDict):
    def extra():
        return "extra"
d = MyDict()
d["a"] = 1
r = d.extra()
r_type_ok = isinstance(d, collections.OrderedDict)
""")
    assert interp.env.get('r') == "extra"
    assert interp.env.get('r_type_ok') is True


def test_dotted_base_class_name_multiple_inheritance():
    interp = run("""
import collections
class Mixin:
    def greet():
        return "hi"
class MyDict(Mixin, collections.OrderedDict):
    pass
d = MyDict()
r = d.greet()
""")
    assert interp.env.get('r') == "hi"


def test_class_keyword_argument_is_parsed_and_ignored():
    interp = run("""
class Foo(metaclass=5):
    def bar():
        return 1
f = Foo()
r = f.bar()
""")
    assert interp.env.get('r') == 1


def test_super_init_subclass_falls_through_to_object():
    """super().__init_subclass__(**kwargs) previously raised "Attribute
    '__init_subclass__' not found in super of 'Base'" - the ELSuper
    fallback chain covered __init__/__new__/__repr__/__eq__/etc. as
    object's implicit no-op defaults, but never __init_subclass__,
    even though it's the same kind of cooperative-chain terminator.
    """
    interp = run("""
class Base:
    def __init_subclass__(**kwargs):
        super().__init_subclass__(**kwargs)

class Child(Base):
    pass

r = "ok"
""")
    assert interp.env.get('r') == "ok"


def test_explicit_object_base_class_is_a_harmless_noop():
    """`class Foo(object):` - a common, harmless explicit-base idiom
    (every EL class already implicitly derives from the same default
    object behavior at the end of its MRO) - previously raised "Base
    class must be a class (subclassing the builtin 'object' is not
    supported)" because EL's global `object` is a plain dict of
    default dunders, not an ELClass.
    """
    interp = run("""
class Foo(object):
    def __init__(v):
        self.v = v

f = Foo(5)
r = f.v
""")
    assert interp.env.get('r') == 5


def test_explicit_object_base_class_with_multiple_inheritance():
    interp = run("""
class Mixin:
    def greet():
        return "hi"

class Foo(Mixin, object):
    pass

r = Foo().greet()
""")
    assert interp.env.get('r') == "hi"
