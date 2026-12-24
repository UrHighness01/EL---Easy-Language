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

Any = "Any"
NoReturn = "NoReturn"

def TypeVar(name, *constraints, **kwargs):
    return name

def cast(typ, val):
    return val

def get_type_hints(obj):
    return getattr(obj, "__annotations__", {})
