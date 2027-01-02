# Pure EL enum - a drop-in-style replacement for Python's enum module.
#
# EL has no metaclass support, so instead of Enum's usual EnumMeta
# machinery, this relies on __init_subclass__: subclassing Enum
# rewrites each plain `NAME = value` class attribute into an
# _EnumMember instance exposing .name/.value, and records the member
# list (in declaration order, via cls.__annotations__-independent
# ordering from cls.__dict__) for iteration and value lookup.

class _EnumMember:
    def __init__(owner, name, value):
        self._owner = owner
        self.name = name
        self.value = value
    def __repr__():
        # A user-defined __repr__/__str__ override in the Enum
        # subclass body is kept as a plain Function on self._owner
        # (_build_enum_members skips it when building members) - check
        # for one directly on the class's own __dict__ (not inherited
        # from Enum/object) before falling back to the default
        # "<Owner.NAME: value>" formatting.
        if "__repr__" in self._owner.__dict__:
            return _bind_method_to_instance(self._owner.__dict__["__repr__"], self)()
        # A Flag combination with no set bits (e.g. `Flags.A & Flags.B`
        # when disjoint) has no name at all - real Python shows
        # "<Owner: 0>", not "<Owner.0: 0>" (there is no "0" member).
        if getattr(self, '_is_unnamed_combo', false):
            return "<" + self._owner.__name__ + ": " + repr(self.value) + ">"
        return "<" + self._owner.__name__ + "." + self.name + ": " + repr(self.value) + ">"
    def __str__():
        if "__str__" in self._owner.__dict__:
            return _bind_method_to_instance(self._owner.__dict__["__str__"], self)()
        # StrEnum's str() is the raw value itself (it's a real str
        # subclass), unlike plain Enum's "Owner.NAME".
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return self.value
        # IntEnum/IntFlag's str() (since Python 3.11) is likewise just
        # the underlying int - int.__str__, inherited via the real
        # int-subclass mixin - not the "Owner.NAME" name-based format
        # (which only repr() still shows for these).
        if getattr(self._owner, '_is_int_enum', false):
            return str(self.value)
        # Same no-bits-set case as __repr__ above - real Python shows
        # "Owner(0)", not "Owner.0".
        if getattr(self, '_is_unnamed_combo', false):
            return self._owner.__name__ + "(" + str(self.value) + ")"
        return self._owner.__name__ + "." + self.name
    def __format__(spec):
        # Real Python's Enum.__format__ falls back to str() only for an
        # empty format spec; for a mixed-in type (IntEnum/StrEnum/
        # IntFlag - which are also real int/str instances), a non-empty
        # spec (e.g. f"{Priority.LOW:d}") formats the underlying value
        # using that type's own __format__ instead.
        if spec == "":
            return self.__str__()
        return format(self.value, spec)
    def __eq__(other):
        if "__eq__" in self._owner.__dict__:
            return _bind_method_to_instance(self._owner.__dict__["__eq__"], self)(other)
        if isinstance(other, _EnumMember):
            return self is other
        # StrEnum members compare equal to plain strings (they're real
        # str subclasses in Python), gated the same way Flag/IntFlag
        # gate their own extra behavior via a class-level marker, since
        # _EnumMember is shared across every Enum subclass.
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return self.value == other
        # IntEnum/IntFlag members are real int subclasses in Python, so
        # they compare equal to plain ints too - same gating idea as
        # the StrEnum case above (_EnumMember is shared across every
        # Enum subclass, so this only applies when the value is
        # actually an int and the class opted into int-mixin behavior).
        if isinstance(other, int) and not isinstance(other, bool) and isinstance(self.value, int):
            # Only IntEnum/IntFlag are real int subclasses in Python (both
            # set _is_int_enum - see IntFlag below); a plain Flag member
            # (int-valued but NOT int-mixed-in) must NOT compare equal to
            # a bare int, e.g. `class F(Flag): A = 1` then `F.A == 1` is
            # False in real Python, unlike `class IF(IntFlag): A = 1`
            # where `IF.A == 1` is True. Previously this also matched on
            # bare _is_flag_enum, wrongly making plain Flag int-equal too.
            if getattr(self._owner, '_is_int_enum', false):
                return self.value == other
        return NotImplemented
    def __hash__():
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return hash(self.value)
        # IntEnum/IntFlag members are real int subclasses in Python, and
        # they compare equal to plain ints (see __eq__ above) - so they
        # must hash equal to that int too, or dict/set lookups mixing a
        # member and its bare int value (e.g. `d[Color.RED]` then
        # `d[1]`) silently miss despite `Color.RED == 1` being True.
        if getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int):
            return hash(self.value)
        return hash((self._owner.__name__, self.name))
    def __getattr__(name):
        # A regular method the user defined in the Enum subclass body
        # (e.g. `def describe(): return self.name.lower()`) is a plain
        # Function on self._owner (_build_enum_members skips it when
        # building members, so it's never consumed into a bogus
        # member) - _EnumMember isn't actually an instance of
        # self._owner (EL has no metaclass to make real Python's
        # "members are instances of their own Enum class" trick work
        # here), so normal attribute dispatch can't find/bind it;
        # fetch it directly and bind it to this member by hand.
        if hasattr(self._owner, name):
            candidate = getattr(self._owner, name)
            if type(candidate).__name__ == "Function":
                return _bind_method_to_instance(candidate, self)
            # @property (class-level access of a property attribute
            # gives the descriptor object itself, same as real Python -
            # the getter is only invoked for *instance* access, which
            # is exactly this case) - bind fget to this member and
            # call it immediately, unlike a plain method above.
            if hasattr(candidate, "fget") and candidate.fget is not null:
                bound_getter = _bind_method_to_instance(candidate.fget, self)
                return bound_getter()
        # StrEnum members behave like real strings in most contexts
        # (.upper(), .split(), str concatenation via `in` on a dict of
        # str keys, ...) - delegate any attribute _EnumMember itself
        # doesn't define to the wrapped string, same int-value-gating
        # idea as __int__/__index__ above.
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return getattr(self.value, name)
        raise AttributeError(name)
    # Flag/IntFlag members can be bitwise-combined (`Flags.A | Flags.B`),
    # unlike plain Enum members - gated on the owning class opting in via
    # _is_flag_enum (set by Flag below), since EL's member class is
    # shared across every Enum subclass (no per-class metaclass to give
    # Flag its own member type the way real Python's EnumMeta does).
    def __or__(other):
        if not isinstance(other, _EnumMember) or not getattr(self._owner, '_is_flag_enum', false):
            return NotImplemented
        return self._owner._combined_member(self.value | other.value)
    def __and__(other):
        if not isinstance(other, _EnumMember) or not getattr(self._owner, '_is_flag_enum', false):
            return NotImplemented
        return self._owner._combined_member(self.value & other.value)
    def __xor__(other):
        if not isinstance(other, _EnumMember) or not getattr(self._owner, '_is_flag_enum', false):
            return NotImplemented
        return self._owner._combined_member(self.value ^ other.value)
    def __invert__():
        if not getattr(self._owner, '_is_flag_enum', false):
            return NotImplemented
        mask = 0
        for m in self._owner._members_:
            mask = mask | m.value
        return self._owner._combined_member((~self.value) & mask)
    def __contains__(other):
        if isinstance(other, _EnumMember) and getattr(self._owner, '_is_flag_enum', false):
            return (self.value & other.value) == other.value
        # StrEnum members are real str subclasses in Python, so `in`
        # does a substring check against the wrapped value (same
        # int-value-gating idea as __int__/__getattr__ above), e.g.
        # "ed" in Color.RED is True when Color.RED's value is "red".
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return other in self.value
        return false
    def __bool__():
        return self.value != 0
    def __len__():
        # Only StrEnum members are real strings with a length - plain
        # Enum members have no len() in real Python.
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return len(self.value)
        raise TypeError("object of type '" + self._owner.__name__ + "' has no len()")
    def __getitem__(index):
        # Indexing/slicing a StrEnum member behaves like indexing the
        # underlying string (Color.RED[0], Color.RED[1:3], ...).
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return self.value[index]
        raise TypeError("'" + self._owner.__name__ + "' object is not subscriptable")
    def __iter__():
        # Iterating a StrEnum member iterates its characters, like a
        # plain string - gated the same way as the other str-mixin
        # behaviors above (distinct from Enum.__iter__ on the class
        # itself, which iterates members).
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            return iter(self.value)
        raise TypeError("'" + self._owner.__name__ + "' object is not iterable")
    # Only IntEnum/IntFlag members behave like plain ints (int(), hex(),
    # ordering, arithmetic, ...) - they're real int subclasses in real
    # Python, both marked via _is_int_enum (set directly on IntEnum, and
    # on IntFlag below since IntFlag is also a genuine int subclass,
    # unlike plain Flag). Previously these all gated on "self.value
    # happens to be an int" instead, which wrongly gave a *plain*
    # Enum/Flag member (e.g. `class Color(Enum): RED = 1`) int()
    # conversion, ordering and arithmetic too - real Python raises
    # TypeError for `int(Color.RED)`, `Color.RED < Color.GREEN`, etc.
    def __int__():
        if getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int):
            return self.value
        raise TypeError("int() argument must be a string, a bytes-like object or a real number, not '" + self._owner.__name__ + "'")
    def __index__():
        return self.__int__()
    def __lt__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value < other
    def __le__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value <= other
    def __gt__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value > other
    def __ge__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value >= other
    def __add__(other):
        # StrEnum members are real str subclasses in Python, so they
        # support string concatenation (e.g. `Color.RED + "x"`) the same
        # way IntEnum members support int arithmetic below.
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            if isinstance(other, _EnumMember):
                other = other.value
            if not isinstance(other, str):
                return NotImplemented
            return self.value + other
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value + other
    def __radd__(other):
        if getattr(self._owner, '_is_str_enum', false) and isinstance(self.value, str):
            if not isinstance(other, str):
                return NotImplemented
            return other + self.value
        return self.__add__(other)
    def __sub__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value - other
    def __rsub__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if not isinstance(other, (int, float)):
            return NotImplemented
        return other - self.value
    def __mul__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value * other
    def __rmul__(other):
        return self.__mul__(other)
    def __truediv__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value / other
    def __rtruediv__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if not isinstance(other, (int, float)):
            return NotImplemented
        return other / self.value
    def __floordiv__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value // other
    def __rfloordiv__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if not isinstance(other, (int, float)):
            return NotImplemented
        return other // self.value
    def __mod__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value % other
    def __rmod__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if not isinstance(other, (int, float)):
            return NotImplemented
        return other % self.value
    def __pow__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if isinstance(other, _EnumMember):
            other = other.value
        if not isinstance(other, (int, float)):
            return NotImplemented
        return self.value ** other
    def __rpow__(other):
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            return NotImplemented
        if not isinstance(other, (int, float)):
            return NotImplemented
        return other ** self.value
    def __neg__():
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            raise TypeError("bad operand type for unary -: '" + self._owner.__name__ + "'")
        return -self.value
    def __pos__():
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            raise TypeError("bad operand type for unary +: '" + self._owner.__name__ + "'")
        return self.value
    def __abs__():
        if not (getattr(self._owner, '_is_int_enum', false) and isinstance(self.value, int)):
            raise TypeError("bad operand type for abs(): '" + self._owner.__name__ + "'")
        return abs(self.value)

class member:
    # enum.member(value) forces `value` to become an enum member even
    # when it would otherwise be skipped (e.g. a callable) - unwrapped
    # by _build_enum_members() below.
    def __init__(value):
        self.value = value

class nonmember:
    # enum.nonmember(value) forces `value` to stay a plain class
    # attribute rather than becoming an enum member, even when it
    # would otherwise be treated as one (e.g. a plain int).
    def __init__(value):
        self.value = value

class auto:
    # Placeholder for enum.auto(): its actual value is resolved later
    # by _build_enum_members() (sequential for plain Enum, powers of
    # two for Flag/IntFlag), not at construction time - this class just
    # marks "assign me a value" via isinstance(val, auto).
    def __init__():
        pass

def _build_enum_members(cls, next_auto_value):
    """Shared __init_subclass__ body for Enum/Flag: rewrites each plain
    `NAME = value` class attribute into an _EnumMember, resolving any
    auto() placeholder via `next_auto_value(last_value)` (sequential
    1,2,3,... for plain Enum; powers of two 1,2,4,8,... for Flag/
    IntFlag, matching Python's own auto() behavior under each).
    `last_value` is whatever value (explicit or auto-resolved) was
    assigned to the immediately preceding NAME, or `null` if this is
    the first member - matching real Python's auto(), which continues
    from the last *actual* value rather than from a plain call
    counter, so an explicit override or a gap is picked up correctly
    (e.g. `RED = 5` then `GREEN = auto()` yields 6, not 2). A later
    NAME sharing an earlier member's value becomes an alias (Python's
    own behavior): its attribute is rebound to the existing canonical
    member (so e.g. `Color.RED is Color.CRIMSON`), and it's excluded
    from cls._members_ (so iteration only yields canonical members).
    """
    cls.__members__ = {}
    members = []
    last_value = null
    for name in list(keys(cls.__dict__)):
        if name.startswith("_"):
            continue
        val = cls.__dict__[name]
        if isinstance(val, _EnumMember):
            continue
        if isinstance(val, nonmember):
            setattr(cls, name, val.value)
            continue
        forced_member = isinstance(val, member)
        if forced_member:
            val = val.value
        # A regular method/property/staticmethod/classmethod defined in
        # the Enum subclass body (e.g. `def describe(): ...`) isn't a
        # member value, even though it's a non-underscore class
        # attribute - real Python's EnumMeta skips callables/
        # descriptors the same way (unless explicitly wrapped in
        # enum.member() to force member creation anyway). Without this,
        # every such method was silently swallowed into a bogus
        # _EnumMember wrapping the function itself as its "value",
        # destroying the method.
        if not forced_member and (callable(val) or hasattr(val, "fget") or hasattr(val, "func")):
            continue
        if isinstance(val, auto):
            val = next_auto_value(last_value)
        last_value = val
        existing = null
        for m in members:
            if m.value == val:
                existing = m
                break
        if existing is not null:
            setattr(cls, name, existing)
            cls.__members__[name] = existing
            continue
        new_member = _EnumMember(cls, name, val)
        # A user-defined __init__ in the Enum subclass body (e.g.
        # `def __init__(value, extra): self.extra = extra`) runs with
        # the new member bound as self, matching real Python's Enum -
        # it's a common pattern for attaching extra per-member data.
        # When the member's value is a tuple, it's unpacked as that
        # __init__'s positional args (Python's own convention for
        # multi-arg members, e.g. `RED = 1, "warm"`); otherwise the
        # bare value is passed as the single argument.
        if "__init__" in cls.__dict__:
            bound_init = _bind_method_to_instance(cls.__dict__["__init__"], new_member)
            if isinstance(val, tuple):
                bound_init(*val)
            else:
                bound_init(val)
        setattr(cls, name, new_member)
        members = members + [new_member]
        cls.__members__[name] = new_member
    cls._members_ = members


class Enum:
    def __init_subclass__():
        def _next(last_value):
            # Continue from the last actual value (explicit or
            # auto-resolved), not a plain running counter - matches
            # real Python's auto() under Enum.
            if last_value is not null and isinstance(last_value, int):
                return last_value + 1
            return 1
        _build_enum_members(cls, _next)

    def __new__(value, names=null):
        # Functional API: Enum("Color", ["RED", "GREEN"]) /
        # Enum("Color", "RED GREEN") / Enum("Color", {"RED": 1}) /
        # Enum("Color", [("RED", 1)]) builds a new enum class with those
        # members (real Python's EnumMeta.__call__ form).
        if names is not null:
            ns = {}
            if isinstance(names, str):
                n = 1
                for nm in names.replace(",", " ").split():
                    ns[nm] = n
                    n = n + 1
            elif isinstance(names, dict):
                for k in names:
                    ns[k] = names[k]
            else:
                n = 1
                for item in names:
                    if isinstance(item, tuple) or isinstance(item, list):
                        ns[item[0]] = item[1]
                    else:
                        ns[item] = n
                        n = n + 1
            return type(value, (cls,), ns)
        if not hasattr(cls, "_members_"):
            raise TypeError("<enum '" + cls.__name__ + "'> has no members; specify names=() if you meant to create a new, empty, enum")
        # Enum(value) -> look up the member with that value, like Python's
        # EnumClass(value) constructor-as-lookup.
        for m in cls._members_:
            if m.value == value:
                return m
        # Real Python consults the user's _missing_ hook before raising.
        if hasattr(cls, "_missing_"):
            missing = cls._missing_(value)
            if missing is not null:
                return missing
        raise ValueError(repr(value) + " is not a valid " + cls.__name__)

    def __init__(value):
        pass

    @classmethod
    def __iter__():
        return iter(cls._members_)

    @classmethod
    def __len__():
        # len(SomeEnum) -> the number of canonical members, matching real
        # Python's EnumMeta.__len__ (aliases aren't counted - cls._members_
        # already excludes them, see _build_enum_members above).
        return len(cls._members_)

    @classmethod
    def __repr__():
        # str(SomeEnum)/repr(SomeEnum) -> "<enum 'SomeEnum'>", matching
        # real Python's EnumMeta.__repr__ (e.g. `str(Color)` ==
        # "<enum 'Color'>"), not the generic "<class 'Color'>" that
        # str()/repr() fall back to for every other plain ELClass.
        return "<enum '" + cls.__name__ + "'>"

    def __class_getitem__(name):
        # EnumClass["NAME"] -> the member with that exact declared name
        # (including aliases), like Python's enum. Implicitly a
        # classmethod to the interpreter (no @classmethod needed/wanted
        # here - see eval_expr's Index handling for ELClass).
        if name in cls.__members__:
            return cls.__members__[name]
        raise KeyError(name)

    @classmethod
    def _combined_member(value):
        # Builds the pseudo-member for a Flag bitwise combination (e.g.
        # Flags.A | Flags.B), decomposing `value` into the names of
        # whichever single-bit members it contains, joined with "|" -
        # not registered in cls._members_, matching Python's own
        # unnamed-combination Flag members. If the combination's value
        # exactly matches an existing named member (e.g. combo & A ==
        # A), return that canonical member itself rather than a fresh
        # pseudo-member - _EnumMember.__eq__ compares by identity, so a
        # fresh one would never compare equal to the real member even
        # though it represents the exact same flag combination.
        for m in cls._members_:
            if m.value == value:
                return m
        parts = []
        for m in cls._members_:
            if m.value != 0 and (m.value & value) == m.value:
                parts = parts + [m.name]
        name = "|".join(parts) if parts else str(value)
        member = _EnumMember(cls, name, value)
        if not parts:
            member._is_unnamed_combo = true
        return member

class IntEnum(Enum):
    _is_int_enum = true

class Flag(Enum):
    _is_flag_enum = true
    def __init_subclass__():
        def _next(last_value):
            # Next power of two strictly greater than the last actual
            # value, continuing from an explicit override/gap too
            # (e.g. `A = 8` then `B = auto()` yields 16, not 2).
            if last_value is not null and isinstance(last_value, int) and last_value > 0:
                bit = 1
                while bit <= last_value:
                    bit = bit << 1
                return bit
            return 1
        _build_enum_members(cls, _next)

class IntFlag(Flag):
    # IntFlag is a genuine int subclass in real Python (unlike plain
    # Flag), so it needs both markers: _is_flag_enum for the bitwise
    # ops (__or__/__and__/__xor__/__invert__/__contains__) and
    # _is_int_enum for int()/ordering/arithmetic/int-equality.
    _is_int_enum = true

class StrEnum(Enum):
    _is_str_enum = true

def unique(cls):
    # Raise if any name is an alias (maps to a value another, earlier
    # name already claimed), matching enum.unique's real behavior.
    aliases = []
    for name in cls.__members__:
        member = cls.__members__[name]
        if member.name != name:
            aliases = aliases + [name + " -> " + member.name]
    if aliases:
        raise ValueError("duplicate values found in " + cls.__name__ + ": " + ", ".join(aliases))
    return cls
