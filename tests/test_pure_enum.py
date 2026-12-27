"""Tests for the pure EL enum module (enum.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_enum_member_name_and_value(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_value = Color.RED.value
r_name = Color.RED.name
""", monkeypatch)
    assert env["r_value"] == 1
    assert env["r_name"] == "RED"


def test_enum_member_repr(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
r = str(Color.RED)
""", monkeypatch)
    assert env["r"] == "Color.RED"


def test_enum_member_repr_includes_value(monkeypatch):
    # repr() (what list-of-members/print(list(...)) uses for each
    # element) must include the member's value like real Python's
    # "<Color.RED: 1>", not just str()'s bare "Color.RED".
    env = run("""
from enum import Enum, Flag
class Color(Enum):
    RED = 1
    GREEN = 2
r = repr(Color.RED)
members_repr = repr(list(Color))

class Perm(Flag):
    R = 1
    W = 2
combined_repr = repr(Perm.R | Perm.W)
""", monkeypatch)
    assert env["r"] == "<Color.RED: 1>"
    assert env["members_repr"] == "[<Color.RED: 1>, <Color.GREEN: 2>]"
    assert env["combined_repr"] == "<Perm.R|W: 3>"


def test_enum_len_counts_canonical_members_only(monkeypatch):
    # len(SomeEnum) (real Python's EnumMeta.__len__) counts only canonical
    # members, excluding aliases - EL has no metaclass, so this went
    # through a generic len()/ELClass path that previously didn't exist
    # at all, raising "object of type 'ELClass' has no len()".
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    CRIMSON = 1
    BLUE = 2
n = len(Color)
""", monkeypatch)
    assert env["n"] == 2


def test_enum_member_equality(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_eq = (Color.RED == Color.RED)
r_neq = (Color.RED == Color.GREEN)
""", monkeypatch)
    assert env["r_eq"] is True
    assert env["r_neq"] is False


def test_enum_iteration(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3
names = []
for c in Color:
    names.append(c.name)
""", monkeypatch)
    assert env["names"] == ["RED", "GREEN", "BLUE"]


def test_enum_value_lookup_constructor(monkeypatch):
    env = run("""
from enum import Enum
class Status(Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
r = Status("active")
r_name = r.name
""", monkeypatch)
    assert env["r_name"] == "ACTIVE"


def test_enum_value_lookup_invalid_raises_value_error(monkeypatch):
    code = """
from enum import Enum
class Status(Enum):
    ACTIVE = "active"
caught = false
try:
    Status("nope")
except ValueError:
    caught = true
"""
    env = run(code, monkeypatch)
    assert env["caught"] is True


def test_enum_members_are_identity_distinct(monkeypatch):
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
r_is = (Color.RED is Color.RED)
r_isnot = (Color.RED is Color.GREEN)
""", monkeypatch)
    assert env["r_is"] is True
    assert env["r_isnot"] is False


def test_enum_auto_assigns_sequential_ints(monkeypatch):
    # Regression: auto() instances were stored as members' raw .value
    # without unwrapping, so Color.RED.value was an <auto object ...>
    # instead of the sequential int 1/2/3 Python's enum.auto() gives.
    env = run("""
from enum import Enum, auto
class Color(Enum):
    RED = auto()
    GREEN = auto()
    BLUE = auto()
r_red = Color.RED.value
r_green = Color.GREEN.value
r_blue = Color.BLUE.value
""", monkeypatch)
    assert env["r_red"] == 1
    assert env["r_green"] == 2
    assert env["r_blue"] == 3


def test_enum_auto_resets_per_class(monkeypatch):
    # Regression: auto._counter was a single counter shared across every
    # Enum subclass ever defined in the program, so a second class's
    # auto() sequence continued from wherever the first class left off
    # instead of restarting at 1, unlike Python's enum.
    env = run("""
from enum import Enum, auto
class A(Enum):
    X = auto()
    Y = auto()
class B(Enum):
    P = auto()
    Q = auto()
r_ax = A.X.value
r_ay = A.Y.value
r_bp = B.P.value
r_bq = B.Q.value
""", monkeypatch)
    assert env["r_ax"] == 1
    assert env["r_ay"] == 2
    assert env["r_bp"] == 1
    assert env["r_bq"] == 2


def test_enum_auto_mixed_with_explicit_values(monkeypatch):
    # Note: r_c is 11 (continuing from B's explicit value of 10), not 2
    # - see test_auto_continues_from_last_explicit_value below for the
    # regression this previously got wrong (a plain auto()-call counter
    # independent of explicit values, yielding 2 here instead).
    env = run("""
from enum import Enum, auto
class Mix(Enum):
    A = auto()
    B = 10
    C = auto()
r_a = Mix.A.value
r_b = Mix.B.value
r_c = Mix.C.value
""", monkeypatch)
    assert env["r_a"] == 1
    assert env["r_b"] == 10
    assert env["r_c"] == 11


def test_list_of_enum_class_iterates_members(monkeypatch):
    """list(Color)/for m in Color: previously raised "'ELClass' object
    is not iterable" - every iteration entry point (list()/tuple()/
    iter()/for) only ever dispatched __iter__ for an ELInstance, never
    for the class itself, even though Enum.__iter__ is a classmethod
    specifically meant to make the class iterable.
    """
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
    BLUE = 3
as_list = list(Color)
names = [m.name for m in Color]
""", monkeypatch)
    assert [m.name for m in env["as_list"]] == ["RED", "GREEN", "BLUE"]
    assert env["names"] == ["RED", "GREEN", "BLUE"]


def test_int_flag_missing_class_and_bitwise_combination(monkeypatch):
    """enum.IntFlag didn't exist at all ("Cannot resolve base class
    'enum.IntFlag'"), and Flag members couldn't be bitwise-combined
    (`Flags.A | Flags.B` raised "unsupported operand type(s) for |").
    """
    env = run("""
from enum import Flag, IntFlag

class Flags(Flag):
    A = 1
    B = 2
    C = 4

combo = Flags.A | Flags.B
r_contains_a = Flags.A in combo
r_contains_c = Flags.C in combo
r_and = (combo & Flags.A) == Flags.A

class IntFlags(IntFlag):
    X = 1
    Y = 2

ix = IntFlags.X | IntFlags.Y
r_int_contains = IntFlags.X in ix
""", monkeypatch)
    assert env["r_contains_a"] is True
    assert env["r_contains_c"] is False
    assert env["r_and"] is True
    assert env["r_int_contains"] is True


def test_plain_enum_does_not_support_bitwise_or(monkeypatch):
    """Only Flag/IntFlag members combine with |; a plain Enum's members
    must still raise, matching real Python (Color.RED | Color.GREEN is
    a TypeError there too)."""
    env = run("""
from enum import Enum
class Color(Enum):
    RED = 1
    GREEN = 2
caught = false
try:
    Color.RED | Color.GREEN
except TypeError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_intflag_int_conversion(monkeypatch):
    # Regression test: int(intflag_member) raised "int() argument must
    # be a string, a bytes-like object or a real number, not
    # '_EnumMember'" - _EnumMember had no __int__/__index__ at all.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    env = run("""
import enum
class Perm(enum.IntFlag):
    READ = 1
    WRITE = 2
    EXEC = 4
p = Perm.READ | Perm.WRITE
r_int = int(p)
""", monkeypatch)
    assert env["r_int"] == 3


def test_plain_enum_int_conversion_still_rejected(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    env = run("""
import enum
class Color(enum.Enum):
    RED = "red"
caught = false
try:
    int(Color.RED)
except TypeError:
    caught = true
""", monkeypatch)
    assert env["caught"] is True


def test_flag_auto_uses_powers_of_two(monkeypatch):
    # Regression test: enum.auto() under Flag/IntFlag produced
    # sequential ints (1, 2, 3) instead of powers of two (1, 2, 4),
    # which breaks bitwise combination entirely (3 would collide with
    # READ|WRITE). Plain Enum's auto() must stay sequential.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    env = run("""
import enum
class Perm(enum.Flag):
    READ = enum.auto()
    WRITE = enum.auto()
    EXEC = enum.auto()
r_read = Perm.READ.value
r_write = Perm.WRITE.value
r_exec = Perm.EXEC.value

class Color(enum.Enum):
    RED = enum.auto()
    BLUE = enum.auto()
    GREEN = enum.auto()
r_red = Color.RED.value
r_blue = Color.BLUE.value
r_green = Color.GREEN.value
""", monkeypatch)
    assert (env["r_read"], env["r_write"], env["r_exec"]) == (1, 2, 4)
    assert (env["r_red"], env["r_blue"], env["r_green"]) == (1, 2, 3)


def test_duplicate_value_becomes_alias(monkeypatch):
    # Regression test: a member sharing an earlier member's value
    # should be an alias (identity-equal to the canonical member,
    # excluded from iteration) like Python's enum, not a distinct
    # member.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    env = run("""
import enum
class Color(enum.Enum):
    RED = 1
    CRIMSON = 1
    BLUE = 2
r_alias = Color.RED is Color.CRIMSON
r_members = [m.name for m in Color]
""", monkeypatch)
    assert env["r_alias"] is True
    assert env["r_members"] == ["RED", "BLUE"]


def test_members_dict_and_name_subscript(monkeypatch):
    # Regression test: __members__ (an ordered name->member dict,
    # including aliases) and EnumClass["NAME"] subscript lookup were
    # both missing entirely.
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    env = run("""
import enum
class Color(enum.Enum):
    RED = 1
    CRIMSON = 1
    BLUE = 2
r_members_keys = list(Color.__members__.keys())
r_by_name = Color["RED"]
r_alias_by_name = Color["CRIMSON"]
""", monkeypatch)
    assert env["r_members_keys"] == ["RED", "CRIMSON", "BLUE"]
    assert env["r_by_name"].name == "RED"
    assert env["r_alias_by_name"] is env["r_by_name"]


def test_intenum_ordering(monkeypatch):
    # Regression test: IntEnum members had no comparison dunders at
    # all, so ordering (which IntEnum supports since it's an int
    # subclass) raised "not supported between instances".
    env = run("""
from enum import IntEnum
class Priority(IntEnum):
    LOW = 1
    HIGH = 2
r_gt = Priority.HIGH > Priority.LOW
r_lt = Priority.LOW < Priority.HIGH
r_ge = Priority.HIGH >= Priority.HIGH
r_le = Priority.LOW <= 1
""", monkeypatch)
    assert env["r_gt"] is True
    assert env["r_lt"] is True
    assert env["r_ge"] is True
    assert env["r_le"] is True


def test_intenum_arithmetic(monkeypatch):
    env = run("""
from enum import IntEnum
class Priority(IntEnum):
    LOW = 1
    HIGH = 2
r_add = Priority.HIGH + 1
r_radd = 1 + Priority.HIGH
r_sub = Priority.HIGH - Priority.LOW
r_rsub = 5 - Priority.HIGH
""", monkeypatch)
    assert env["r_add"] == 3
    assert env["r_radd"] == 3
    assert env["r_sub"] == 1
    assert env["r_rsub"] == 3


def test_strenum_behaves_like_str(monkeypatch):
    # Regression test: StrEnum didn't exist at all. Members should
    # equal plain strings, str()-format to the raw value (not
    # "Owner.NAME" like plain Enum), delegate string methods, and hash
    # the same as the plain string (so a member works as a dict key
    # matching a plain-string key).
    env = run("""
from enum import StrEnum
class Status(StrEnum):
    ACTIVE = "active"
    DONE = "done"

r_eq = Status.ACTIVE == "active"
r_str = str(Status.ACTIVE)
r_upper = Status.ACTIVE.upper()
r_hash_matches = hash(Status.ACTIVE) == hash("active")
d = {"active": 1}
r_dict_get = d.get(Status.ACTIVE)
r_in = Status.ACTIVE in d
""", monkeypatch)
    assert env["r_eq"] is True
    assert env["r_str"] == "active"
    assert env["r_upper"] == "ACTIVE"
    assert env["r_hash_matches"] is True
    assert env["r_dict_get"] == 1
    assert env["r_in"] is True


def test_unique_decorator(monkeypatch):
    env = run("""
from enum import Enum, unique

caught = null
try:
    @unique
    class Bad(Enum):
        A = 1
        B = 1
except ValueError as e:
    caught = str(e)

@unique
class Good(Enum):
    A = 1
    B = 2
good_members = list(Good)
""", monkeypatch)
    assert env["caught"] is not None
    assert "Bad" in env["caught"]
    assert len(env["good_members"]) == 2


def test_user_defined_method_on_enum_members(monkeypatch):
    # Regression test: a regular method defined in an Enum subclass
    # body (e.g. `def describe(): return self.name.lower()`) was
    # silently swallowed into a bogus _EnumMember wrapping the
    # function itself as its "value" (_build_enum_members treated
    # every non-underscore class attribute as a potential member),
    # corrupting both the method and the member list/iteration/
    # __members__. Fixed by skipping callables/descriptors when
    # building members, and by having _EnumMember.__getattr__ look up
    # and bind such a method onto the member by hand (it isn't
    # actually an instance of its owning Enum class, unlike real
    # Python, so normal attribute dispatch can't find it).
    env = run("""
from enum import Enum, auto

class Status(Enum):
    ACTIVE = auto()
    INACTIVE = auto()
    def describe():
        return self.name.lower()

described = Status.ACTIVE.describe()
members = list(Status)
member_names = list(Status.__members__.keys())
""", monkeypatch)
    assert env["described"] == "active"
    assert len(env["members"]) == 2
    assert env["member_names"] == ["ACTIVE", "INACTIVE"]


def test_property_on_enum_members(monkeypatch):
    # Regression test: a @property defined in an Enum subclass body
    # wasn't handled by _EnumMember.__getattr__'s method-binding fix
    # above - class-level access of a property gives the descriptor
    # object itself (same as real Python), which isn't a plain
    # Function, so `member.sides` returned the raw PropertyDescriptor
    # instead of invoking its getter.
    env = run("""
from enum import Enum, auto

class Shape(Enum):
    CIRCLE = auto()
    SQUARE = auto()

    @property
    def sides():
        if self == Shape.CIRCLE:
            return 0
        return 4

circle_sides = Shape.CIRCLE.sides
square_sides = Shape.SQUARE.sides
""", monkeypatch)
    assert env["circle_sides"] == 0
    assert env["square_sides"] == 4


def test_custom_str_and_repr_override_on_enum(monkeypatch):
    # Regression test: a user-defined __str__/__repr__ in an Enum
    # subclass body was completely ignored - _EnumMember's own
    # hardcoded __str__/__repr__ always won, since dunder dispatch
    # resolves on _EnumMember itself, never checking the owning
    # class's own override.
    env = run("""
from enum import Enum

class Color(Enum):
    RED = 1
    GREEN = 2

    def __str__():
        return "Color:" + self.name

s = str(Color.RED)
f = f"{Color.RED}"
""", monkeypatch)
    assert env["s"] == "Color:RED"
    assert env["f"] == "Color:RED"


def test_custom_eq_override_on_enum(monkeypatch):
    # Regression test: a user-defined __eq__ in an Enum subclass body
    # was ignored the same way __str__/__repr__ were - _EnumMember's
    # own hardcoded __eq__ always won.
    env = run("""
from enum import Enum

class Color(Enum):
    RED = 1
    GREEN = 2

    def __eq__(other):
        if isinstance(other, Color):
            return self.value == other.value
        return self.value == other

eq_int = Color.RED == 1
eq_member = Color.RED == Color.RED
""", monkeypatch)
    assert env["eq_int"] is True
    assert env["eq_member"] is True


def test_enum_class_str_and_repr_match_python_enummeta(monkeypatch):
    # Regression test: str()/repr() on the Enum *class* itself (not a
    # member) previously fell through to the generic ELClass formatting
    # ("<class 'Color'>"), but real Python's EnumMeta.__repr__ makes
    # str(SomeEnum)/repr(SomeEnum) == "<enum 'SomeEnum'>" instead. This
    # covers str()/repr()/print()/f-string formatting, all of which have
    # their own separate stringification path in the interpreter.
    env = run("""
from enum import Enum

class Color(Enum):
    RED = 1
    GREEN = 2

s = str(Color)
r = repr(Color)
fs = f"{Color}"
fr = f"{Color!r}"
""", monkeypatch)
    assert env["s"] == "<enum 'Color'>"
    assert env["r"] == "<enum 'Color'>"
    assert env["fs"] == "<enum 'Color'>"
    assert env["fr"] == "<enum 'Color'>"


def test_auto_continues_from_last_explicit_value(monkeypatch):
    # Regression test: auto() previously used a plain running call
    # counter (1, 2, 3, ...) completely independent of any explicit
    # values assigned earlier in the same class, so `RED = 5` followed
    # by `GREEN = auto()` wrongly yielded 1 instead of 6. Real Python's
    # auto() continues from the last *actual* value (explicit or
    # auto-resolved), picking up overrides and gaps correctly.
    env = run("""
from enum import Enum, auto

class Color(Enum):
    RED = 5
    GREEN = auto()
    BLUE = auto()

class Gap(Enum):
    X = auto()
    Y = 10
    Z = auto()

green = Color.GREEN.value
blue = Color.BLUE.value
x = Gap.X.value
y = Gap.Y.value
z = Gap.Z.value
""", monkeypatch)
    assert env["green"] == 6
    assert env["blue"] == 7
    assert env["x"] == 1
    assert env["y"] == 10
    assert env["z"] == 11


def test_flag_auto_continues_from_last_explicit_value(monkeypatch):
    # Same bug as above, but for Flag's power-of-two auto() sequence:
    # an explicit override (`C = 16`) must make the next auto() yield
    # the next power of two after it (32), not just double the running
    # counter of auto() calls made so far.
    env = run("""
from enum import Flag, auto

class Flags(Flag):
    A = auto()
    B = auto()
    C = 16
    D = auto()

a = Flags.A.value
b = Flags.B.value
c = Flags.C.value
d = Flags.D.value
""", monkeypatch)
    assert env["a"] == 1
    assert env["b"] == 2
    assert env["c"] == 16
    assert env["d"] == 32
