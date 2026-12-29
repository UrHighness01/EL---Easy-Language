"""Tests for pure EL dataclasses module (pure_stdlib/dataclasses.el).

make_dataclass() relies on the 3-arg type(name, bases, namespace) form and
on self.__class__ / cls.__name__ being available on EL instances/classes --
neither existed in the interpreter before this module was wired up with
real tests (see el/interpreter.py ELInstance.get_attr / ELClass.get_attr
and el/builtins.py builtin_type).
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


MAKE_POINT = """import dataclasses
Point = dataclasses.make_dataclass("Point", ["x", "y"])
"""


def test_construct_and_access_fields(monkeypatch):
    env = run(MAKE_POINT + """
p = Point(1, 2)
x = p.x
y = p.y
""", monkeypatch)
    assert env["x"] == 1
    assert env["y"] == 2


def test_missing_required_args_raise_type_error(monkeypatch):
    """CPython's dataclass __init__ raises TypeError for a missing required
    field; previously EL silently defaulted the field to null."""
    env = run(MAKE_POINT + """
caught = null
try:
    Point(9)
except TypeError as e:
    caught = str(e)
""", monkeypatch)
    assert "missing 1 required positional argument: 'y'" in env["caught"]


def test_str_and_repr(monkeypatch):
    env = run(MAKE_POINT + """
p = Point(1, 2)
s = str(p)
r = repr(p)
""", monkeypatch)
    assert env["s"] == "Point(x=1, y=2)"
    assert env["r"] == "Point(x=1, y=2)"


def test_equality_same_values(monkeypatch):
    env = run(MAKE_POINT + """
a = Point(1, 2)
b = Point(1, 2)
eq = a == b
""", monkeypatch)
    assert env["eq"] is True


def test_equality_different_values(monkeypatch):
    env = run(MAKE_POINT + """
a = Point(1, 2)
b = Point(3, 4)
eq = a == b
""", monkeypatch)
    assert env["eq"] is False


def test_equality_against_non_dataclass(monkeypatch):
    env = run(MAKE_POINT + """
a = Point(1, 2)
eq_int = a == 42
eq_str = a == "nope"
""", monkeypatch)
    assert env["eq_int"] is False
    assert env["eq_str"] is False


def test_equality_against_different_dataclass_with_same_fields(monkeypatch):
    # Real Python's generated __eq__ only compares equal when
    # other.__class__ is self.__class__: two unrelated dataclasses
    # that happen to share field names and values must NOT be equal,
    # even though both pass is_dataclass().
    env = run("""import dataclasses
PointA = dataclasses.make_dataclass("PointA", ["x", "y"])
PointB = dataclasses.make_dataclass("PointB", ["x", "y"])
a = PointA(1, 2)
b = PointB(1, 2)
eq = a == b
neq = a != b
""", monkeypatch)
    assert env["eq"] is False
    assert env["neq"] is True


def test_asdict(monkeypatch):
    env = run(MAKE_POINT + """
p = Point(1, 2)
d = dataclasses.asdict(p)
""", monkeypatch)
    assert env["d"] == {"x": 1, "y": 2}


def test_is_dataclass_true_and_false(monkeypatch):
    env = run(MAKE_POINT + """
p = Point(1, 2)
yes = dataclasses.is_dataclass(p)
no_int = dataclasses.is_dataclass(42)
no_str = dataclasses.is_dataclass("hi")
no_dict = dataclasses.is_dataclass({"x": 1})
""", monkeypatch)
    assert env["yes"] is True
    assert env["no_int"] is False
    assert env["no_str"] is False
    assert env["no_dict"] is False


def test_fields(monkeypatch):
    # fields() returns a tuple of Field objects (each with a .name),
    # matching real Python, not a bare tuple/list of name strings.
    env = run(MAKE_POINT + """
p = Point(1, 2)
f = [field.name for field in dataclasses.fields(p)]
""", monkeypatch)
    assert env["f"] == ["x", "y"]


def test_fields_exposes_type_and_default(monkeypatch):
    # Regression test: fields() used to just return the bare list of
    # field-name strings _fields is internally stored as, instead of
    # real dataclasses.fields()'s tuple of Field objects - `f.name for
    # f in fields(x)`, the common idiom, crashed with "'str' object
    # has no attribute 'name'".
    env = run("""
import dataclasses

@dataclasses.dataclass
class Point:
    x: int
    y: int = 5

all_fields = dataclasses.fields(Point)
first = all_fields[0]
second = all_fields[1]
first_name = first.name
first_type_name = str(first.type)
second_default = second.default
""", monkeypatch)
    assert env["first_name"] == "x"
    assert "int" in env["first_type_name"]
    assert env["second_default"] == 5


def test_two_dataclasses_are_independent(monkeypatch):
    env = run("""import dataclasses
Point = dataclasses.make_dataclass("Point", ["x", "y"])
Color = dataclasses.make_dataclass("Color", ["r", "g", "b"])
p = Point(1, 2)
c = Color(255, 0, 0)
p_fields = [f.name for f in dataclasses.fields(p)]
c_fields = [f.name for f in dataclasses.fields(c)]
p_str = str(p)
c_str = str(c)
""", monkeypatch)
    assert env["p_fields"] == ["x", "y"]
    assert env["c_fields"] == ["r", "g", "b"]
    assert env["p_str"] == "Point(x=1, y=2)"
    assert env["c_str"] == "Color(r=255, g=0, b=0)"


def test_dataclass_decorator_basic(monkeypatch):
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int = 0

p = Point(1, 2)
r_x = p.x
r_y = p.y
r_repr = str(p)
""", monkeypatch)
    assert env['r_x'] == 1
    assert env['r_y'] == 2
    assert env['r_repr'] == "Point(x=1, y=2)"


def test_dataclass_decorator_default_applied(monkeypatch):
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int = 0

p = Point(1)
r_y = p.y
""", monkeypatch)
    assert env['r_y'] == 0


def test_dataclass_decorator_eq(monkeypatch):
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

r_eq = (Point(1, 2) == Point(1, 2))
r_neq = (Point(1, 2) == Point(1, 3))
""", monkeypatch)
    assert env['r_eq'] is True
    assert env['r_neq'] is False


def test_dataclass_decorator_field_default_factory_not_shared(monkeypatch):
    env = run("""
from dataclasses import dataclass, field

@dataclass
class Box:
    items: list = field(default_factory=list)

b1 = Box()
b1.items.append(1)
b2 = Box()
r1 = b1.items
r2 = b2.items
""", monkeypatch)
    assert env['r1'] == [1]
    assert env['r2'] == []


def test_dataclass_decorator_kwargs(monkeypatch):
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

p = Point(x=5, y=10)
r_x = p.x
r_y = p.y
""", monkeypatch)
    assert env['r_x'] == 5
    assert env['r_y'] == 10


def test_dataclass_calls_post_init(monkeypatch):
    # Regression: the @dataclass-generated __init__ set all fields but
    # never checked for/called __post_init__, so the standard
    # "derive/normalize a field after construction" pattern silently
    # never ran.
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int
    label: str = "unlabeled"

    def __post_init__():
        self.label = self.label.upper()

p = Point(1, 2)
r_label = p.label
""", monkeypatch)
    assert env['r_label'] == "UNLABELED"


def test_dataclass_without_post_init_still_works(monkeypatch):
    env = run("""
from dataclasses import dataclass

@dataclass
class Point:
    x: int
    y: int

p = Point(1, 2)
r = [p.x, p.y]
""", monkeypatch)
    assert env['r'] == [1, 2]


def test_astuple(monkeypatch):
    env = run("""
import dataclasses

@dataclasses.dataclass
class P:
    x: int
    y: int = 5

t = dataclasses.astuple(P(1))
""", monkeypatch)
    assert env['t'] == (1, 5)


def test_replace(monkeypatch):
    env = run("""
import dataclasses

@dataclasses.dataclass
class P:
    x: int
    y: int = 5

p = P(1)
q = dataclasses.replace(p, y=9)
same = q is p
p_y = p.y
q_y = q.y
""", monkeypatch)
    assert env['same'] is False
    assert env['p_y'] == 5
    assert env['q_y'] == 9


def test_make_dataclass_with_tuple_field_entries(monkeypatch):
    # Regression test: make_dataclass's documented, common tuple form
    # ((name, type) or (name, type, default)) extracted the whole
    # tuple's str() as the "field name" instead of just the name,
    # producing field names like "('x', <class 'int'>)" - breaking
    # __init__/__repr__/__eq__ entirely for this form.
    env = run("""
import dataclasses
Point = dataclasses.make_dataclass("Point", [("x", int), ("y", int, 0)])
p = Point(5)
x = p.x
y = p.y
r = repr(p)
""", monkeypatch)
    assert env["x"] == 5
    assert env["y"] == 0
    assert env["r"] == "Point(x=5, y=0)"


def test_make_dataclass_with_field_default_factory(monkeypatch):
    env = run("""
import dataclasses
Holder = dataclasses.make_dataclass("Holder", [("items", list, dataclasses.field(default_factory=list))])
h1 = Holder()
h1.items.append(1)
h2 = Holder()
r1 = h1.items
r2 = h2.items
""", monkeypatch)
    assert env["r1"] == [1]
    assert env["r2"] == []


def test_fields_exposes_default_factory_for_make_dataclass(monkeypatch):
    # Regression test: fields() looked up a field's default_factory
    # under the `_factories` attribute, which is only where the
    # @dataclass decorator path stores it. make_dataclass() stores its
    # per-field default_factory callables under `_default_factories`
    # instead, so fields() always reported default_factory=null for a
    # make_dataclass field built with field(default_factory=...), even
    # though __init__ itself correctly used that factory.
    env = run("""
import dataclasses
Holder = dataclasses.make_dataclass("Holder", [("items", list, dataclasses.field(default_factory=list))])
all_fields = dataclasses.fields(Holder)
factory = all_fields[0].default_factory
factory_result = factory()
""", monkeypatch)
    assert callable(env["factory"])
    assert env["factory_result"] == []


def test_field_accepts_and_ignores_extra_kwargs(monkeypatch):
    # Regression test: field(repr=False) (a common real dataclasses
    # idiom) crashed with "Unexpected keyword args: repr" since
    # field() had no **kwargs catch-all.
    env = run("""
import dataclasses

@dataclasses.dataclass
class Config:
    name: str
    secret: str = dataclasses.field(default=null, repr=false)

c = Config("x")
r_name = c.name
""", monkeypatch)
    assert env["r_name"] == "x"


def test_fields_accepts_the_class_itself(monkeypatch):
    # Regression test: dataclasses.fields() accepts either a dataclass
    # instance or the dataclass itself (matching real Python) -
    # fields(SomeDataclass) crashed with "Attribute '__class__' not
    # found on class 'X'" (a class has no __class__ of its own in EL).
    env = run("""
import dataclasses
Point = dataclasses.make_dataclass("Point", [("x", int), ("y", int)])
r = [f.name for f in dataclasses.fields(Point)]
""", monkeypatch)
    assert env["r"] == ["x", "y"]


def test_make_dataclass_frozen_order_eq_kwargs(monkeypatch):
    # Regression test: make_dataclass had no frozen=/order=/eq=
    # support at all (unlike the @dataclass decorator form, which
    # already supported them) - `make_dataclass(..., frozen=True)`
    # silently ignored it instead of making the instance read-only.
    env = run("""
import dataclasses
P = dataclasses.make_dataclass("P", [("a", int)], frozen=true)
p = P(5)
caught = ""
try:
    p.a = 10
except AttributeError as e:
    caught = str(e)
""", monkeypatch)
    assert env["caught"] == "cannot assign to field 'a' (frozen dataclass)"


def test_kw_only_marker_and_field_kw_only(monkeypatch):
    """dataclasses.KW_ONLY didn't exist at all in the pure overlay
    (Python 3.10+ API), and field(kw_only=true) was silently ignored.
    Fields after the KW_ONLY pseudo-field (or marked kw_only) must not
    consume positional args, and __match_args__ must exclude them."""
    env = run("""
from dataclasses import dataclass, KW_ONLY, field

@dataclass
class C:
    x: int
    _: KW_ONLY
    y: int = 0

c = C(1, y=2)
c2 = C(1)
match_args = C.__match_args__

@dataclass
class D:
    a: int
    b: int = field(default=0, kw_only=true)

d = D(1, b=9)
d2 = D(1)
""", monkeypatch)
    assert env["c"].x == 1 and env["c"].y == 2
    assert env["c2"].x == 1 and env["c2"].y == 0
    assert env["match_args"] == ("x",)
    assert env["d"].a == 1 and env["d"].b == 9
    assert env["d2"].a == 1 and env["d2"].b == 0


def test_make_dataclass_accepts_keyword_args(monkeypatch):
    """make_dataclass-created __init__ only took *args and silently
    ignored keyword arguments - P(x=1, y=2) left every field null
    instead of raising or filling them. Keyword arguments now fill
    fields, and field(kw_only=true) in the tuple form works too."""
    env = run("""
from dataclasses import make_dataclass, field
P = make_dataclass("P", ["x", "y"])
p = P(x=1, y=2)
p2 = P(3, y=4)
Q = make_dataclass("Q", ["a", ("b", int, field(default=0, kw_only=true))])
q = Q(1, b=3)
""", monkeypatch)
    assert env["p"].x == 1 and env["p"].y == 2
    assert env["p2"].x == 3 and env["p2"].y == 4
    assert env["q"].a == 1 and env["q"].b == 3


def test_default_eq_frozen_false_is_unhashable(monkeypatch):
    """Real Python: a dataclass with eq=True (the default) and
    frozen=False (the default) is unhashable -- __hash__ is set to
    None because value-based __eq__ would be inconsistent with the
    inherited identity-based __hash__. Previously dataclasses.el left
    __hash__ untouched in this case, so hash(instance) silently
    succeeded using identity hash instead of raising TypeError, for
    both make_dataclass() and the @dataclass decorator."""
    env = run("""
from dataclasses import make_dataclass, dataclass

Point = make_dataclass("Point", ["x", "y"])
p = Point(1, 2)
raised_make_dataclass = false
try:
    hash(p)
except TypeError:
    raised_make_dataclass = true

@dataclass
class Q:
    x: int = 1

q = Q(1)
raised_decorator = false
try:
    hash(q)
except TypeError:
    raised_decorator = true

FrozenPoint = make_dataclass("FrozenPoint", ["x", "y"], frozen=true)
fp = FrozenPoint(1, 2)
frozen_hash_ok = hash(fp) == hash(fp)

@dataclass(eq=false)
class R:
    x: int = 1

r = R(1)
eq_false_hash_ok = hash(r) == hash(r)
""", monkeypatch)
    assert env["raised_make_dataclass"] is True
    assert env["raised_decorator"] is True
    assert env["frozen_hash_ok"] is True
    assert env["eq_false_hash_ok"] is True
