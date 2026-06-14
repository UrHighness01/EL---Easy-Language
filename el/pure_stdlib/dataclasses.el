# Pure EL Dataclasses Module
# Simple data class creation without Python FFI
#
# API:
#   dataclasses.make_dataclass(name, fields) -> class
#   dataclasses.asdict(obj) -> dict
#   dataclasses.is_dataclass(obj) -> bool
#   dataclasses.fields(obj) -> list

def _dataclass_init(self):
    i = 0
    while i < len(self.__args):
        # Positional args map to field order
        pass
    fields = self.__class__._fields
    fi = 0
    while fi < len(fields):
        fname = fields[fi]
        if fi < len(self.__args):
            setattr(self, fname, self.__args[fi])
        else:
            setattr(self, fname, null)
        fi = fi + 1

def _dataclass_repr(self):
    parts = []
    fields = self.__class__._fields
    i = 0
    while i < len(fields):
        fname = fields[i]
        val = getattr(self, fname) if hasattr(self, fname) else null
        parts = append(parts, fname + "=" + str(val))
        i = i + 1
    return self.__class__.__name__ + "(" + join(", ", parts) + ")"

def _dataclass_eq(self, other):
    try:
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
    except e:
        return false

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

def is_dataclass(obj):
    try:
        return obj._is_dataclass == true
    except e:
        return false

def fields(obj):
    return obj.__class__._fields
