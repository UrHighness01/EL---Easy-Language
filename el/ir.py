from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import List, Tuple, Any


class Op(IntEnum):
    CONST = 0
    LOAD = 1
    STORE = 2
    ADD = 3
    SUB = 4
    MUL = 5
    DIV = 6
    POP = 7
    JUMP = 8
    JUMP_IF_FALSE = 9
    RETURN = 10
    CMP = 11  # compare top two, push boolean; arg encodes op kind
    CALL = 12  # call with argcount in arg
    MOD = 13   # modulo
    FLOORDIV = 14  # // floor division
    POW = 15       # exponentiation
    DUP = 16       # duplicate top of stack
    NEG = 17       # numeric negation
    NOT = 18       # boolean not
    MAKE_LIST = 19  # create list of arg elements
    MAKE_TUPLE = 20 # create tuple of arg elements
    MAKE_DICT = 21  # create dict with arg key/value pairs
    INDEX = 22      # sequence indexing
    SLICE = 23      # slicing; arg is bitmask for start(1), end(2), step(4)
    IN = 24         # membership: a in b
    LEN = 25        # length of top of stack
    LOAD_GLOBAL = 26  # load global by name (arg is const index for str)
    GET_ITER = 27   # obtain iterator from iterable on stack
    FOR_ITER = 28   # iterate: push next item or jump to arg if exhausted
    MAKE_SET = 29   # create set of arg elements
    LIST_APPEND = 30  # pop value and list; append; push list
    SET_ADD = 31      # pop value and set; add; push set
    DICT_SET = 32     # pop value, key, dict; set item; push dict
    STORE_GLOBAL = 33 # store global by name (arg is const index for str)
    # Extended call: callee + (poslist, kwdict) on stack
    CALL_EX = 34
    # Mutations/helpers
    LIST_EXTEND = 35   # pop iterable, list; extend; push list
    DICT_UPDATE = 36   # pop mapping, dict; update; push dict
    SWAP = 37          # swap top two stack items
    ROT3 = 38          # rotate top three items left: [A,B,C] -> [B,C,A]
    # Exceptions
    PUSH_TRY = 39      # push handler with jump target (arg is ip)
    POP_TRY = 40       # pop last handler
    RAISE = 41         # raise exception (pop value)
    RERAISE = 42       # re-raise current exception
    # Attributes
    LOAD_ATTR = 43     # pop obj; push getattr(obj, name) where name is const[str] in arg
    STORE_ATTR = 44    # pop value, obj; setattr or mapping set; arg is const[str]
    ISINSTANCE = 45    # pop type, pop obj; push isinstance(obj, type)
    LOAD_CURRENT_EXC = 46  # push current exception object for the active frame
    # Closures / upvalues (LOAD_UPVALUE is used; others reserved for future writeable upvalues)
    LOAD_UPVALUE = 47      # load value from an upvalue slot using an effective local index
    STORE_UPVALUE = 48     # (reserved) store value into an upvalue slot at effective local index
    CAPTURE_UPVALUE = 49   # (reserved) convert a local to a capture cell and push it
    CLOSURE = 50           # build a runtime closure: stack [..., fn, up1, up2, ...]; arg = nup
    AND = 51               # bitwise AND: pop b, a; push a & b
    OR = 52                # bitwise OR: pop b, a; push a | b
    XOR = 53               # bitwise XOR: pop b, a; push a ^ b
    NOT_BITWISE = 54       # bitwise NOT: pop a; push ~a
    SHL = 55               # left shift: pop b, a; push a << b
    SHR = 56               # right shift: pop b, a; push a >> b


@dataclass
class Instr:
    op: Op
    arg: int | None = None
    # (line, col) for debugging
    loc: Tuple[int, int] | None = None


@dataclass
class Chunk:
    constants: List[Any]
    code: List[Instr]
    nlocals: int = 0

    def add_const(self, value: Any) -> int:
        try:
            idx = self.constants.index(value)
        except ValueError:
            self.constants.append(value)
            idx = len(self.constants) - 1
        return idx

    def emit(self, op: Op, arg: int | None = None, loc: Tuple[int, int] | None = None) -> None:
        self.code.append(Instr(op, arg, loc))

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return "\n".join(
            f"{i:04d}: {ins.op.name} {'' if ins.arg is None else ins.arg} @ {ins.loc}"
            for i, ins in enumerate(self.code)
        )


@dataclass
class FunctionValue:
    chunk: "Chunk"
    nparams: int
    name: str | None = None
    # Optional signature metadata for advanced calls
    params: list[str] | None = None
    vararg: str | None = None
    kwvar: str | None = None
    defaults: dict[str, Any] | None = None
    # Internal VM mechanism: a unique sentinel object used to detect missing
    # arguments for parameters that have defaults. The compiler emits a prologue
    # that compares params to this sentinel and fills defaults accordingly.
    default_sentinel: Any | None = None
    # Names of upvalues this function expects at runtime (in order). When present,
    # the VM will attach captured values via a Closure wrapper.
    upvalue_names: list[str] | None = None
    # Effective base index in frame.locals where upvalue slots begin.
    # If None, VM falls back to nparams + var/kw.
    upvalue_base: int | None = None


def assemble_simple_expr_add(a: int, b: int) -> Chunk:
    """
    Tiny helper to assemble a chunk that computes a + b and returns it.
    Used for smoke tests.
    """
    c = Chunk(constants=[], code=[], nlocals=0)
    c.emit(Op.CONST, c.add_const(a))
    c.emit(Op.CONST, c.add_const(b))
    c.emit(Op.ADD)
    c.emit(Op.RETURN)
    return c
