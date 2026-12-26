# Pure EL typing - minimal stand-in for Python's typing module.
#
# EL does not enforce type annotations at runtime (same as Python's
# default behavior without a static checker), so this module exists
# purely so `from typing import List, Optional, ...` and subscripted
# generics like `List[int]`, `Dict[str, int]`, `Optional[int]` parse
# and evaluate without error - their values are inert placeholders.

class _GenericAlias:
    def __init__(name, args=null):
        self.name = name
        self.args = args
    def __getitem__(args):
        return _GenericAlias(self.name, args)
    def __repr__():
        if self.args is null:
            return self.name
        if type(self.args) == "tuple":
            arg_strs = [str(a) for a in self.args]
        else:
            arg_strs = [str(self.args)]
        return self.name + "[" + ", ".join(arg_strs) + "]"

List = _GenericAlias("List")
Dict = _GenericAlias("Dict")
Set = _GenericAlias("Set")
FrozenSet = _GenericAlias("FrozenSet")
Tuple = _GenericAlias("Tuple")
Optional = _GenericAlias("Optional")
Union = _GenericAlias("Union")
Callable = _GenericAlias("Callable")
Iterable = _GenericAlias("Iterable")
Iterator = _GenericAlias("Iterator")
Sequence = _GenericAlias("Sequence")
Mapping = _GenericAlias("Mapping")
Type = _GenericAlias("Type")
Generic = _GenericAlias("Generic")
Literal = _GenericAlias("Literal")
Protocol = _GenericAlias("Protocol")
Final = _GenericAlias("Final")
ClassVar = _GenericAlias("ClassVar")
Annotated = _GenericAlias("Annotated")

Any = "Any"
NoReturn = "NoReturn"

class NamedTuple:
    # Class-based `class Point(NamedTuple): x: int; y: int` form,
    # mirroring collections.namedtuple's _NamedTupleBase behavior:
    # attribute access by field name, positional indexing,
    # iteration/unpacking, length, equality, and repr.
    def __init_subclass__():
        cls._fields = tuple(getattr(cls, "__annotations__", []))

    def __init__(*args, **kwargs):
        field_names = self.__class__._fields
        i = 0
        while i < len(field_names):
            fname = field_names[i]
            if i < len(args):
                setattr(self, fname, args[i])
            elif fname in kwargs:
                setattr(self, fname, kwargs[fname])
            elif hasattr(self.__class__, fname):
                setattr(self, fname, getattr(self.__class__, fname))
            else:
                raise TypeError(self.__class__.__name__ + "() missing required argument: '" + fname + "'")
            i = i + 1

    def _astuple():
        return tuple([getattr(self, f) for f in self.__class__._fields])

    def __iter__():
        return iter(self._astuple())

    def __getitem__(i):
        return self._astuple()[i]

    def __len__():
        return len(self.__class__._fields)

    def __eq__(other):
        # A NamedTuple is a real tuple subclass in Python, so it
        # compares equal to a plain tuple with the same values too -
        # not just another instance of the exact same NamedTuple class.
        if isinstance(other, self.__class__):
            return self._astuple() == other._astuple()
        if isinstance(other, (tuple, list)):
            return self._astuple() == tuple(other)
        return NotImplemented

    def _replace(**kwargs):
        values = dict(self._asdict())
        for k in kwargs:
            if k not in values:
                raise ValueError("Got unexpected field names: [" + repr(k) + "]")
            values[k] = kwargs[k]
        return self.__class__(**values)

    def __hash__():
        return hash(self._astuple())

    def __repr__():
        parts = [f + "=" + repr(getattr(self, f)) for f in self.__class__._fields]
        return self.__class__.__name__ + "(" + ", ".join(parts) + ")"

    def _asdict():
        result = {}
        for f in self.__class__._fields:
            result[f] = getattr(self, f)
        return result


class TypedDict:
    # `class Movie(TypedDict): title: str; year: int` - matching real
    # Python, constructing a subclass (Movie(title=..., year=...))
    # just returns a plain dict; TypedDict itself contributes no
    # actual runtime behavior/validation, purely a static-typing aid.
    def __new__(*args, **kwargs):
        if args:
            return dict(args[0], **kwargs)
        return dict(**kwargs)

def TypeVar(name, *constraints, **kwargs):
    return name

def NewType(name, tp):
    # Real Python's NewType returns a callable identity function (at
    # runtime it just returns its argument unchanged - the "new type"
    # is purely a static-checker fiction) tagged with __name__ and
    # __supertype__, matching what real code inspects it for.
    def _new_type(x):
        return x
    _new_type.__name__ = name
    _new_type.__qualname__ = name
    _new_type.__supertype__ = tp
    return _new_type

def cast(typ, val):
    return val

def get_type_hints(obj):
    return getattr(obj, "__annotations__", {})

def runtime_checkable(cls):
    # Real Python's @runtime_checkable enables isinstance()/
    # issubclass() against a Protocol by generating a structural
    # __subclasshook__ - EL's Protocol is just a subclassable marker
    # with no such auto-generated hook (a Protocol subclass can define
    # its own __subclasshook__ by hand, which isinstance()/issubclass()
    # already dispatch), so this is a no-op pass-through rather than
    # raising "Symbol 'runtime_checkable' not found".
    return cls
