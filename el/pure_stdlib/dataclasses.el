# Pure EL Dataclasses Module
# Simple data class creation without Python FFI
#
# API:
#   dataclasses.make_dataclass(name, fields) -> class
#   dataclasses.asdict(obj) -> dict
#   dataclasses.is_dataclass(obj) -> bool
#   dataclasses.fields(obj) -> list

# Python's dataclasses.FrozenInstanceError is a subclass of
# AttributeError. EL classes can't subclass native Python exception
# types, so expose the name bound directly to AttributeError -
# `from dataclasses import FrozenInstanceError` and
# `except FrozenInstanceError:` work against the frozen-assignment
# error this module raises, at the documented cost of also catching
# any other AttributeError.
FrozenInstanceError = AttributeError

def _dataclass_init(*args, **kwargs):
    fields = self.__class__._fields
    defaults = getattr(self.__class__, "_defaults", {})
    default_factories = getattr(self.__class__, "_default_factories", {})
    kw_only = getattr(self.__class__, "_kw_only_fields", [])
    kw_only_set = set(kw_only) if len(kw_only) > 0 else set()
    known = set(fields)
    for k in kwargs:
        if k not in known:
            raise TypeError(self.__class__.__name__ + ".__init__() got an unexpected keyword argument '" + k + "'")
    fi = 0
    pos_index = 0
    while fi < len(fields):
        fname = fields[fi]
        if fname not in kw_only_set and pos_index < len(args):
            if fname in kwargs:
                raise TypeError(self.__class__.__name__ + ".__init__() got multiple values for argument '" + fname + "'")
            setattr(self, fname, args[pos_index])
            pos_index = pos_index + 1
        elif fname in kwargs:
            setattr(self, fname, kwargs[fname])
        elif fname in default_factories:
            setattr(self, fname, default_factories[fname]())
        elif fname in defaults:
            setattr(self, fname, defaults[fname])
        else:
            if fname in kw_only_set:
                raise TypeError(self.__class__.__name__ + ".__init__() missing 1 required keyword-only argument: '" + fname + "'")
            raise TypeError(self.__class__.__name__ + ".__init__() missing 1 required positional argument: '" + fname + "'")
        fi = fi + 1
    if pos_index < len(args):
        raise TypeError(self.__class__.__name__ + ".__init__() takes " + str(len(fields) - len(kw_only_set)) + " positional argument(s) but " + str(len(args)) + " were given")

def _dataclass_repr():
    parts = []
    fields = self.__class__._fields
    no_repr = getattr(self.__class__, "_no_repr_fields", [])
    i = 0
    while i < len(fields):
        fname = fields[i]
        if fname not in no_repr:
            val = getattr(self, fname) if hasattr(self, fname) else null
            parts = append(parts, fname + "=" + str(val))
        i = i + 1
    return self.__class__.__name__ + "(" + join(", ", parts) + ")"

def _dataclass_eq(other):
    # Real Python's generated __eq__ only compares equal when `other`
    # is the exact same class as `self` (`other.__class__ is
    # self.__class__`); two unrelated dataclasses that happen to share
    # field names/values are NOT equal, and dataclasses compared
    # against a non-dataclass return NotImplemented (which falls back
    # to identity comparison) rather than false. Previously this only
    # checked `is_dataclass(other)` and then compared fields by name,
    # so e.g. make_dataclass("A", ["x","y"])(1,2) == make_dataclass("B",
    # ["x","y"])(1,2) wrongly returned true.
    if not is_dataclass(other):
        return NotImplemented
    if other.__class__ is not self.__class__:
        return NotImplemented
    fields = self.__class__._fields
    no_compare = getattr(self.__class__, "_no_compare_fields", [])
    i = 0
    while i < len(fields):
        fname = fields[i]
        if fname not in no_compare:
            sv = getattr(self, fname) if hasattr(self, fname) else null
            ov = getattr(other, fname) if hasattr(other, fname) else null
            if sv != ov:
                return false
        i = i + 1
    return true

def make_dataclass(name, field_names, frozen=false, order=false, eq=true, unsafe_hash=false, kw_only=false, **ignored_kwargs):
    # Each entry in `field_names` is either a plain field-name string,
    # or Python's real make_dataclass tuple form: (name, type) or
    # (name, type, default-or-field()) - only the name (and, for the
    # 3-tuple form, a default) actually matter at runtime, since EL
    # doesn't enforce annotations. Extracting the whole tuple's str()
    # as the "field name" (the previous behavior) produced field names
    # like "('x', <class 'int'>)" instead of "x", breaking __init__/
    # __repr__/__eq__ entirely for the tuple form - make_dataclass's
    # own documented, common usage.
    cls = type(name, (), {})
    cls._is_dataclass = true
    cls._fields = []
    defaults = {}
    default_factories = {}
    kw_only_fields = []
    no_repr_fields = []
    no_compare_fields = []
    i = 0
    while i < len(field_names):
        f = field_names[i]
        if type(f) == "str":
            fname = f
        else:
            fname = f[0]
            if len(f) >= 3:
                spec = f[2]
                if isinstance(spec, _FieldSpec):
                    if spec.default_factory is not null:
                        # Deferred to __init__ time (not called here,
                        # once, at class-creation time) so a mutable
                        # default (e.g. default_factory=list) isn't
                        # shared across every instance - the exact bug
                        # default_factory exists to avoid.
                        default_factories[fname] = spec.default_factory
                    else:
                        defaults[fname] = spec.default
                    if spec.kw_only == true:
                        kw_only_fields = append(kw_only_fields, fname)
                    if spec.repr_flag == false:
                        no_repr_fields = append(no_repr_fields, fname)
                    if spec.compare_flag == false:
                        no_compare_fields = append(no_compare_fields, fname)
                else:
                    defaults[fname] = spec
        cls._fields = append(cls._fields, fname)
        i = i + 1
    if kw_only:
        kw_only_fields = list(cls._fields)
    cls._defaults = defaults
    cls._default_factories = default_factories
    cls._kw_only_fields = kw_only_fields
    cls._no_repr_fields = no_repr_fields
    cls._no_compare_fields = no_compare_fields
    cls.__match_args__ = tuple([f for f in cls._fields if f not in set(kw_only_fields)])
    cls.__init__ = _dataclass_init
    cls.__repr__ = _dataclass_repr
    cls.__str__ = _dataclass_repr
    if eq:
        cls.__eq__ = _dataclass_eq
    if order:
        cls.__lt__ = _dataclass_lt
    if frozen:
        cls.__setattr__ = _dataclass_setattr_frozen
    # Hash rules, matching CPython's dataclass table:
    # - eq + frozen: generated __hash__
    # - unsafe_hash=true: generated __hash__ (even with frozen=false, or eq=false)
    # - eq (only), not frozen, not unsafe_hash: __hash__ = None (unhashable)
    # - eq=false, not unsafe_hash: leave inherited __hash__ untouched
    if (eq and frozen) or unsafe_hash:
        cls.__hash__ = _dataclass_hash
    elif eq:
        # Real Python: eq=True (the default) with frozen=False (the
        # default) makes the dataclass UNHASHABLE - the generated
        # __eq__ implies instances compare by value, so the inherited
        # identity-based __hash__ would be inconsistent with __eq__,
        # and Python sets __hash__ = None rather than leave a broken
        # one in place. Previously this module left __hash__ untouched
        # whenever frozen was false, so e.g.
        # hash(make_dataclass("P", ["x"])(1)) silently succeeded using
        # identity hash instead of raising TypeError like real Python.
        cls.__hash__ = null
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

class Field:
    # Matches the shape real dataclasses.fields() entries expose - EL
    # doesn't enforce types, so `.type` is whatever annotation
    # expression was written (or null if there wasn't one), not a
    # real resolved type object.
    def __init__(name, type_, default, default_factory):
        self.name = name
        self.type = type_
        self.default = default
        self.default_factory = default_factory

    def __repr__():
        return "Field(name=" + repr(self.name) + ")"

def fields(obj):
    # Matching real dataclasses.fields(), `obj` may be either a
    # dataclass instance OR the dataclass itself - a class has no
    # __class__ of its own (classes aren't instances of themselves in
    # EL), so `obj.__class__._fields` crashed with "Attribute
    # '__class__' not found on class 'X'" for the common
    # `fields(SomeDataclass)` form (passing the class, not an
    # instance).
    #
    # Regression: this used to just return the bare list of field-name
    # strings `_fields` is internally stored as, instead of real
    # dataclasses.fields()'s tuple of Field objects (each exposing
    # .name/.type/.default/.default_factory) - `f.name for f in
    # fields(x)`, the common idiom, crashed with "'str' object has no
    # attribute 'name'".
    cls = obj.__class__ if hasattr(obj, "__class__") else obj
    names = cls._fields
    annotations = getattr(cls, "__annotations__", {})
    defaults = getattr(cls, "_defaults", {})
    # make_dataclass() stores per-field default_factory callables under
    # `_default_factories`; the @dataclass decorator path stores them
    # under `_factories` instead. Checking only `_factories` here meant
    # fields() always reported default_factory=null for any field built
    # via make_dataclass(..., field(default_factory=...)), even though
    # the factory was in fact registered and used by __init__.
    factories = getattr(cls, "_factories", {})
    if len(factories) == 0:
        factories = getattr(cls, "_default_factories", {})
    result = []
    for name in names:
        type_ = annotations[name] if name in annotations else null
        factory = factories[name] if name in factories else null
        if name in defaults:
            default = defaults[name]
        elif factory is null and hasattr(cls, name):
            # The @dataclass decorator path (as opposed to
            # make_dataclass()) leaves a plain `y: int = 5` default as
            # a bare class attribute `cls.y`, not in a `_defaults`
            # dict - this is also exactly what __init__ itself falls
            # back to.
            default = getattr(cls, name)
        else:
            default = null
        result.append(Field(name, type_, default, factory))
    return tuple(result)

class InitVar:
    # `InitVar[int]` as a field annotation marks a pseudo-field that's
    # accepted as an __init__ parameter (in declaration order among the
    # other fields) and forwarded to __post_init__, but never stored as
    # an instance attribute and never included in repr/eq/fields()/
    # asdict() - matching real Python's dataclasses.InitVar.
    def __class_getitem__(item):
        return cls

class KW_ONLY:
    # Python 3.10+ dataclasses.KW_ONLY marker: `_: KW_ONLY` as a field
    # annotation (the field's name is arbitrary, `_` by convention) is
    # a pseudo-field - not a real field - that turns every field
    # declared after it into a keyword-only __init__ parameter.
    pass

class _FieldSpec:
    # Sentinel returned by field(), recognized by @dataclass to build a
    # field whose default comes from calling default_factory() per
    # instance (so mutable defaults like [] aren't shared across instances).
    def __init__(default=null, default_factory=null, kw_only=false, repr_flag=true, compare_flag=true):
        self.default = default
        self.default_factory = default_factory
        self.kw_only = kw_only
        self.repr_flag = repr_flag
        self.compare_flag = compare_flag

def field(default=null, default_factory=null, kw_only=false, **kwargs):
    # Real dataclasses.field() accepts repr=/compare=/hash=/metadata=.
    # kw_only, repr and compare are honored; hash/metadata stay accepted
    # via **kwargs.
    return _FieldSpec(default, default_factory, kw_only, kwargs.get("repr", true), kwargs.get("compare", true))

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
    no_compare = getattr(self.__class__, "_no_compare_fields", [])
    values = []
    i = 0
    while i < len(fields):
        fname = fields[i]
        if fname not in no_compare:
            values = append(values, getattr(self, fname) if hasattr(self, fname) else null)
        i = i + 1
    return hash(tuple(values))

def _dataclass_lt(other):
    if not is_dataclass(other):
        return NotImplemented
    if other.__class__ is not self.__class__:
        return NotImplemented
    fields = self.__class__._fields
    no_compare = getattr(self.__class__, "_no_compare_fields", [])
    i = 0
    while i < len(fields):
        fname = fields[i]
        if fname not in no_compare:
            sv = getattr(self, fname) if hasattr(self, fname) else null
            ov = getattr(other, fname) if hasattr(other, fname) else null
            if sv != ov:
                return sv < ov
        i = i + 1
    return false

def dataclass(cls=null, frozen=false, order=false, eq=true, unsafe_hash=false, kw_only=false, **ignored_kwargs):
    # Class decorator version of make_dataclass: builds __init__/__repr__/
    # __eq__ from the class's own `name: Type` / `name: Type = value`
    # annotations (in declaration order), honoring field() defaults.
    #
    # Supports both the bare `@dataclass` form (cls is the class itself)
    # and the parenthesized `@dataclass(frozen=true, order=true)` form
    # (cls is null here; returns a decorator closing over these flags).
    if cls is null:
        def decorator(real_cls):
            return dataclass(real_cls, frozen=frozen, order=order, eq=eq, unsafe_hash=unsafe_hash, kw_only=kw_only)
        return decorator
    own_field_names = getattr(cls, "__annotations__", [])
    annotations = getattr(cls, "__annotations__", {})
    # KW_ONLY pseudo-field (`_: KW_ONLY`): not a real field at all -
    # every field declared after it becomes keyword-only (Python
    # 3.10+). field(kw_only=true) marks an individual field keyword-
    # only too.
    own_kw_only = []
    own_no_repr = []
    own_no_compare = []
    filtered_own = []
    in_kw_only_section = false
    for f in own_field_names:
        if annotations.get(f) is KW_ONLY:
            in_kw_only_section = true
            continue
        filtered_own = append(filtered_own, f)
        if in_kw_only_section:
            own_kw_only = append(own_kw_only, f)
        if hasattr(cls, f):
            dv = getattr(cls, f)
            if isinstance(dv, _FieldSpec):
                if (not in_kw_only_section) and dv.kw_only == true:
                    own_kw_only = append(own_kw_only, f)
                if dv.repr_flag == false:
                    own_no_repr = append(own_no_repr, f)
                if dv.compare_flag == false:
                    own_no_compare = append(own_no_compare, f)
    own_field_names = filtered_own
    # InitVar[...] (or bare InitVar) fields participate in __init__'s
    # parameter list and are forwarded to __post_init__, but are never
    # stored as instance attributes and never appear in _fields (so
    # repr/eq/asdict/fields() don't see them) - matching real Python's
    # dataclasses.InitVar.
    own_init_var_names = [f for f in own_field_names if annotations.get(f) is InitVar]
    inherited_init_var_names = list(getattr(cls, "_init_var_fields")) if hasattr(cls, "_init_var_fields") else []
    init_var_names = inherited_init_var_names + own_init_var_names
    # A dataclass subclassing another dataclass must keep the parent's
    # fields too (in parent-then-child declaration order, matching
    # Python), and the parent's per-field default_factory callables -
    # previously only this class's own __annotations__ were used, so a
    # subclass silently dropped every inherited field (including its
    # default_factory, since the base class's field() marker attribute
    # is deleted off the base class once consumed, leaving nothing for
    # a subclass to rediscover on its own).
    inherited_fields = list(getattr(cls, "_all_fields")) if hasattr(cls, "_all_fields") else (list(getattr(cls, "_fields")) if hasattr(cls, "_fields") else [])
    field_names = inherited_fields + [f for f in own_field_names if f not in inherited_fields]
    inherited_kw_only = list(getattr(cls, "_kw_only_fields")) if hasattr(cls, "_kw_only_fields") else []
    kw_only_names = inherited_kw_only + [f for f in own_kw_only if f not in inherited_kw_only]
    if kw_only:
        # @dataclass(kw_only=true): every field (including inherited
        # ones) becomes keyword-only, per CPython.
        kw_only_names = list(field_names)
    kw_only_set = set(kw_only_names)
    inherited_no_repr = list(getattr(cls, "_no_repr_fields")) if hasattr(cls, "_no_repr_fields") else []
    inherited_no_compare = list(getattr(cls, "_no_compare_fields")) if hasattr(cls, "_no_compare_fields") else []
    cls._is_dataclass = true
    cls._all_fields = field_names
    cls._init_var_fields = init_var_names
    cls._kw_only_fields = kw_only_names
    cls._no_repr_fields = inherited_no_repr + [f for f in own_no_repr if f not in inherited_no_repr]
    cls._no_compare_fields = inherited_no_compare + [f for f in own_no_compare if f not in inherited_no_compare]
    cls._fields = [f for f in field_names if f not in init_var_names]
    cls.__match_args__ = tuple([f for f in cls._fields if f not in kw_only_set])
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

    init_var_set = set(init_var_names)

    def __init__(*args, **kwargs):
        init_var_values = []
        pos_index = 0
        known = set(field_names)
        for k in kwargs:
            if k not in known:
                raise TypeError(cls.__name__ + ".__init__() got an unexpected keyword argument '" + k + "'")
        i = 0
        while i < len(field_names):
            fname = field_names[i]
            if fname not in kw_only_set and pos_index < len(args):
                if fname in kwargs:
                    raise TypeError(cls.__name__ + ".__init__() got multiple values for argument '" + fname + "'")
                value = args[pos_index]
                pos_index = pos_index + 1
            elif fname in kwargs:
                value = kwargs[fname]
            elif fname in factories:
                value = factories[fname]()
            elif hasattr(self.__class__, fname):
                value = getattr(self.__class__, fname)
            else:
                # CPython raises TypeError for a missing required field
                # (previously silently left it null), and for passing too
                # many positional args or a positional arg to a kw-only
                # field's position.
                if fname in kw_only_set:
                    raise TypeError(cls.__name__ + ".__init__() missing 1 required keyword-only argument: '" + fname + "'")
                raise TypeError(cls.__name__ + ".__init__() missing 1 required positional argument: '" + fname + "'")
            if fname in init_var_set:
                init_var_values.append(value)
            else:
                setattr(self, fname, value)
            i = i + 1
        if pos_index < len(args):
            raise TypeError(cls.__name__ + ".__init__() takes " + str(len(field_names) - len(kw_only_set)) + " positional argument(s) but " + str(len(args)) + " were given")
        if hasattr(self, "__post_init__"):
            self.__post_init__(*init_var_values)

    cls.__init__ = __init__
    cls.__repr__ = _dataclass_repr
    cls.__str__ = _dataclass_repr
    if eq:
        cls.__eq__ = _dataclass_eq
    if order:
        cls.__lt__ = _dataclass_lt
    if frozen:
        cls.__setattr__ = _dataclass_setattr_frozen
    # Same hash rules as make_dataclass: eq+frozen or unsafe_hash=true
    # generate __hash__; eq alone without frozen makes instances
    # unhashable; eq=false without unsafe_hash leaves __hash__ alone.
    if (eq and frozen) or unsafe_hash:
        cls.__hash__ = _dataclass_hash
    elif eq:
        # See make_dataclass's matching comment: eq=True + frozen=False
        # (dataclass()'s defaults) must make instances unhashable in
        # real Python, not silently fall back to identity hash.
        cls.__hash__ = null
    return cls
