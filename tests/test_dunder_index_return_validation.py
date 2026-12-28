"""Regression test: an EL __index__ dunder must return a real int, like
CPython's PyNumber_Index; a value merely coercible with int() (str,
float, bool) must raise TypeError instead of being silently coerced.

Previously several EL paths did `int(r)` on the __index__ result:
- sequence repetition (`"ab" * Obj()` / `[1, 2] * Obj()` / `Obj() * "ab"`)
- `list *= Obj()` (in-place repeat)
- range()/bin()/hex()/oct()/chr() (builtins _el_index / builtin_range)
- list indexing/slicing assignment, deletion, and slicing bounds
- operator.index() (both the pure-EL and FFI implementations)
- FFI el_to_python conversion (e.g. struct.pack('B', Obj()))

So e.g. an __index__ returning "3" silently produced 3 copies or
range(3), and one returning 3.7 silently truncated to 3, instead of
raising TypeError('__index__ returned non-int ...').
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_code(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


BAD_INDEX_CLASS = """
class BadIndex:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

class GoodIndex:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v

missing = ""
def expect(label, thunk):
    try:
        thunk()
        missing = missing + label + " "
    except TypeError:
        pass
"""


def test_index_return_validated_in_repetition_and_int_builtins():
    env = run_code(BAD_INDEX_CLASS + """
bad_str = BadIndex("3")
bad_float = BadIndex(3.7)
bad_bool = BadIndex(true)
good = GoodIndex(2)
good_cp = GoodIndex(65)

expect("str_mul", lambda: "ab" * bad_str)
expect("rmul_str", lambda: bad_str * "ab")
expect("list_mul", lambda: [1, 2] * bad_str)
expect("str_mul_float", lambda: "ab" * bad_float)
expect("str_mul_bool", lambda: "ab" * bad_bool)
expect("range_str", lambda: list(range(bad_str)))
expect("range_float", lambda: list(range(bad_float)))
expect("range_bool", lambda: list(range(bad_bool)))
expect("bin_str", lambda: bin(bad_str))
expect("hex_float", lambda: hex(bad_float))
expect("oct_str", lambda: oct(bad_str))
expect("chr_str", lambda: chr(bad_str))

ok_str = "ab" * good
ok_list = [1, 2] * good
ok_range = list(range(good))
ok_bin = bin(good)
ok_hex = hex(good)
ok_oct = oct(good)
ok_chr = chr(good_cp)
""")
    assert env["missing"] == ""
    assert env["ok_str"] == "abab"
    assert env["ok_list"] == [1, 2, 1, 2]
    assert env["ok_range"] == [0, 1]
    assert env["ok_bin"] == "0b10"
    assert env["ok_hex"] == "0x2"
    assert env["ok_oct"] == "0o2"
    assert env["ok_chr"] == "A"


def test_index_return_validated_in_indexing_slicing_and_inplace_repeat():
    env = run_code(BAD_INDEX_CLASS + """
bad_str = BadIndex("1")
bad_float = BadIndex(1.5)
good = GoodIndex(1)

def get_bad():
    return [10, 20, 30][bad_str]

def get_slice_bad():
    return [10, 20, 30][:bad_str]

def set_bad():
    lst = [10, 20, 30]
    lst[bad_str] = 99
    return lst

def del_bad():
    lst = [10, 20, 30]
    del lst[bad_str]
    return lst

def slice_assign_bad():
    lst = [10, 20, 30]
    lst[:bad_float] = [1]
    return lst

def slice_del_bad():
    lst = [10, 20, 30]
    del lst[:bad_str]
    return lst

def imul_bad():
    lst = [1, 2]
    lst *= bad_str
    return lst

def imul_float_bad():
    lst = [1, 2]
    lst *= bad_float
    return lst

expect("get", get_bad)
expect("get_slice", get_slice_bad)
expect("set", set_bad)
expect("del", del_bad)
expect("slice_assign", slice_assign_bad)
expect("slice_del", slice_del_bad)
expect("imul", imul_bad)
expect("imul_float", imul_float_bad)

ok_get = [10, 20, 30][good]
ok_slice = [10, 20, 30][:good]
lst_ok = [10, 20, 30]
lst_ok[good] = 99
del lst_ok[good]
""")
    assert env["missing"] == ""
    assert env["ok_get"] == 20
    assert env["ok_slice"] == [10]
    assert env["lst_ok"] == [10, 30]


def test_index_return_validated_by_operator_index_pure_and_ffi(monkeypatch):
    code = """
import operator

class BadIndex:
    def __index__():
        return "3"

class GoodIndex:
    def __index__():
        return 4

bad_raised = false
try:
    operator.index(BadIndex())
except TypeError:
    bad_raised = true

good_val = operator.index(GoodIndex())
plain_val = operator.index(5)
"""
    for mode in ("1", "0"):
        monkeypatch.setenv("EL_PURE_STDLIB", mode)
        env = run_code(code)
        assert env["bad_raised"] is True, f"EL_PURE_STDLIB={mode}"
        assert env["good_val"] == 4
        assert env["plain_val"] == 5


def test_index_return_validated_at_ffi_boundary(monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    env = run_code("""
import struct

class BadIndex:
    def __index__():
        return "5"

raised = false
try:
    struct.pack("B", BadIndex())
except TypeError:
    raised = true
""")
    assert env["raised"] is True
