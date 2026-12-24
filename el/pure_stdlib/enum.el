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
        return self._owner.__name__ + "." + self.name
    def __str__():
        return self._owner.__name__ + "." + self.name
    def __eq__(other):
        if not isinstance(other, _EnumMember):
            return NotImplemented
        return self is other
    def __hash__():
        return hash((self._owner.__name__, self.name))

class Enum:
    def __init_subclass__():
        members = []
        for name in list(keys(cls.__dict__)):
            if name.startswith("_"):
                continue
            val = cls.__dict__[name]
            if isinstance(val, _EnumMember):
                continue
            member = _EnumMember(cls, name, val)
            setattr(cls, name, member)
            members = members + [member]
        cls._members_ = members

    def __new__(value):
        # Enum(value) -> look up the member with that value, like Python's
        # EnumClass(value) constructor-as-lookup.
        for m in cls._members_:
            if m.value == value:
                return m
        raise ValueError(str(value) + " is not a valid " + cls.__name__)

    def __init__(value):
        pass

    @classmethod
    def __iter__():
        return iter(cls._members_)

class IntEnum(Enum):
    pass

class Flag(Enum):
    pass

class auto:
    # Minimal stand-in for enum.auto(): each use increments a shared
    # counter so `X = auto()` assigns sequential ints like Python's.
    _counter = 0
    def __init__():
        auto._counter = auto._counter + 1
        self.value = auto._counter
