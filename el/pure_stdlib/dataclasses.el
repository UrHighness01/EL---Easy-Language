# Pure EL Dataclasses Module
# Simple data class creation without Python FFI
#
# API:
#   dataclasses.make_dataclass(name, fields) -> class
#   dataclasses.asdict(obj) -> dict
#   dataclasses.is_dataclass(obj) -> bool
#   dataclasses.fields(obj) -> list

def _dataclass_init(*args):
    fields = self.__class__._fields
    fi = 0
    while fi < len(fields):
        fname = fields[fi]
        if fi < len(args):
            setattr(self, fname, args[fi])
        else:
            setattr(self, fname, null)
        fi = fi + 1

def _dataclass_repr():
    parts = []
    fields = self.__class__._fields
    i = 0
    while i < len(fields):
        fname = fields[i]
        val = getattr(self, fname) if hasattr(self, fname) else null
        parts = append(parts, fname + "=" + str(val))
        i = i + 1
    return self.__class__.__name__ + "(" + join(", ", parts) + ")"

def _dataclass_eq(other):
    if not is_dataclass(other):
        return false
    fields = self.__class__._fields
    i = 0
    while i < len(fields):
        fname = fields[i]
        sv = getattr(self, fname) if hasattr(self, fname) else null
        ov = getattr(other, fname) if hasattr(other, fname) else null
        if sv != ov:
            return false
        i = i + 1
    return true

def make_dataclass(name, field_names):
    cls = type(name, (), {})
    cls._is_dataclass = true
    cls._fields = []
    i = 0
    while i < len(field_names):
        f = field_names[i]
        if type(f) == "str":
            cls._fields = append(cls._fields, f)
        else:
            cls._fields = append(cls._fields, str(f))
        i = i + 1
    cls.__init__ = _dataclass_init
    cls.__repr__ = _dataclass_repr
    cls.__str__ = _dataclass_repr
    cls.__eq__ = _dataclass_eq
    return cls

def asdict(obj):
    result = {}
    fields = obj.__class__._fields
    i = 0
    while i < len(fields):
        fname = fields[i]
        if hasattr(obj, fname):
            result[fname] = getattr(obj, fname)
        i = i + 1
    return result

def astuple(obj):
    # Returns this dataclass instance as a tuple of its field values, in
    # declaration order - matching Python's dataclasses.astuple.
    fnames = obj.__class__._fields
    result = []
    i = 0
    while i < len(fnames):
        fname = fnames[i]
        if hasattr(obj, fname):
            result = append(result, getattr(obj, fname))
        i = i + 1
    return tuple(result)

def replace(obj, **changes):
    # Returns a new instance of the same class, with the given field
    # values replaced by `changes` - matching Python's
    # dataclasses.replace.
    cls = obj.__class__
    fnames = cls._fields
    values = {}
    i = 0
    while i < len(fnames):
        fname = fnames[i]
        if fname in changes:
            values[fname] = changes[fname]
        elif hasattr(obj, fname):
            values[fname] = getattr(obj, fname)
        i = i + 1
    return cls(**values)

def is_dataclass(obj):
    if not hasattr(obj, "_is_dataclass"):
        return false
    return getattr(obj, "_is_dataclass") == true

def fields(obj):
    return obj.__class__._fields

class _FieldSpec:
    # Sentinel returned by field(), recognized by @dataclass to build a
    # field whose default comes from calling default_factory() per
    # instance (so mutable defaults like [] aren't shared across instances).
    def __init__(default=null, default_factory=null):
        self.default = default
        self.default_factory = default_factory

def field(default=null, default_factory=null):
    return _FieldSpec(default, default_factory)

def _dataclass_setattr_frozen(name, value):
    # Allow the very first assignment per field (made by __init__ itself,
    # via plain `self.x = ...` which also dispatches through
    # __setattr__), but reject any later reassignment - mirroring
    # Python's frozen dataclass, which uses object.__setattr__ internally
    # for its own __init__ and only raises for reassignment afterward.
    if name in self.__dict__:
        raise AttributeError("cannot assign to field '" + name + "' (frozen dataclass)")
    self.__dict__[name] = value

def _dataclass_hash():
    fields = self.__class__._fields
    values = []
    i = 0
    while i < len(fields):
        fname = fields[i]
        values = append(values, getattr(self, fname) if hasattr(self, fname) else null)
        i = i + 1
    return hash(tuple(values))

def _dataclass_lt(other):
    if not is_dataclass(other):
        return NotImplemented
    fields = self.__class__._fields
    i = 0
    while i < len(fields):
        fname = fields[i]
        sv = getattr(self, fname) if hasattr(self, fname) else null
        ov = getattr(other, fname) if hasattr(other, fname) else null
        if sv != ov:
            return sv < ov
        i = i + 1
    return false

def dataclass(cls=null, frozen=false, order=false, eq=true, **ignored_kwargs):
    # Class decorator version of make_dataclass: builds __init__/__repr__/
    # __eq__ from the class's own `name: Type` / `name: Type = value`
    # annotations (in declaration order), honoring field() defaults.
    #
    # Supports both the bare `@dataclass` form (cls is the class itself)
    # and the parenthesized `@dataclass(frozen=true, order=true)` form
    # (cls is null here; returns a decorator closing over these flags).
    if cls is null:
        def decorator(real_cls):
            return dataclass(real_cls, frozen=frozen, order=order, eq=eq)
        return decorator
    own_field_names = getattr(cls, "__annotations__", [])
    # A dataclass subclassing another dataclass must keep the parent's
    # fields too (in parent-then-child declaration order, matching
    # Python), and the parent's per-field default_factory callables -
    # previously only this class's own __annotations__ were used, so a
    # subclass silently dropped every inherited field (including its
    # default_factory, since the base class's field() marker attribute
    # is deleted off the base class once consumed, leaving nothing for
    # a subclass to rediscover on its own).
    inherited_fields = list(getattr(cls, "_fields")) if hasattr(cls, "_fields") else []
    field_names = inherited_fields + [f for f in own_field_names if f not in inherited_fields]
    cls._is_dataclass = true
    cls._fields = field_names
    factories = dict(getattr(cls, "_factories")) if hasattr(cls, "_factories") else {}
    for fname in own_field_names:
        if hasattr(cls, fname):
            default_val = getattr(cls, fname)
            if isinstance(default_val, _FieldSpec):
                if default_val.default_factory is not null:
                    factories[fname] = default_val.default_factory
                    delattr(cls, fname)
                else:
                    setattr(cls, fname, default_val.default)
    cls._factories = factories

    def __init__(*args, **kwargs):
        i = 0
        while i < len(field_names):
            fname = field_names[i]
            if i < len(args):
                setattr(self, fname, args[i])
            elif fname in kwargs:
                setattr(self, fname, kwargs[fname])
            elif fname in factories:
                setattr(self, fname, factories[fname]())
            elif hasattr(self.__class__, fname):
                setattr(self, fname, getattr(self.__class__, fname))
            else:
                setattr(self, fname, null)
            i = i + 1
        if hasattr(self, "__post_init__"):
            self.__post_init__()

    cls.__init__ = __init__
    cls.__repr__ = _dataclass_repr
    cls.__str__ = _dataclass_repr
    if eq:
        cls.__eq__ = _dataclass_eq
    if order:
        cls.__lt__ = _dataclass_lt
    if frozen:
        cls.__setattr__ = _dataclass_setattr_frozen
        if eq:
            cls.__hash__ = _dataclass_hash
    return cls
