"""Regression test: several builtins that accept an int accepted only a
plain int, not a custom int-like ELInstance implementing __index__
(falling back to __int__) - unlike the real Python builtins they mirror,
which all go through the __index__ protocol.

- range(MyInt(3)) raised "int() argument must be a string, a bytes-like
  object or a real number, not 'ELInstance'" (range() used plain Python
  int() directly instead of EL's own __index__-aware int() builtin).
- bin()/hex()/oct() had the same bug.
- "x" * MyInt(3) (sequence repetition) raised "can't multiply sequence
  by non-int of type 'ELInstance'" - in real Python this goes through
  __index__, not __mul__/__rmul__, so a MyInt defining only __index__
  (no __mul__) hit no dunder dispatch at all.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


MYINT_CLASS = """
class MyInt:
    def __init__(v):
        self.v = v
    def __index__():
        return self.v
"""


def test_range_accepts_dunder_index():
    interp = run_code(MYINT_CLASS + """
result = list(range(MyInt(3)))
"""
    )
    assert interp.env.get("result") == [0, 1, 2]


def test_bin_hex_oct_accept_dunder_index():
    interp = run_code(MYINT_CLASS + """
r_bin = bin(MyInt(5))
r_hex = hex(MyInt(255))
r_oct = oct(MyInt(8))
"""
    )
    assert interp.env.get("r_bin") == "0b101"
    assert interp.env.get("r_hex") == "0xff"
    assert interp.env.get("r_oct") == "0o10"


def test_string_and_list_repetition_accept_dunder_index():
    interp = run_code(MYINT_CLASS + """
r_str = "ab" * MyInt(3)
r_list = [1, 2] * MyInt(2)
r_rmul_str = MyInt(3) * "ab"
"""
    )
    assert interp.env.get("r_str") == "ababab"
    assert interp.env.get("r_list") == [1, 2, 1, 2]
    assert interp.env.get("r_rmul_str") == "ababab"


def test_slice_bounds_accept_dunder_index():
    """lst[MyInt(1):MyInt(3)] raised "Slice error: slice indices must be
    integers or None or have an __index__ method" even though MyInt
    *does* define __index__ - the slice-bound values were passed
    straight into Python's slice() without ever being dispatched
    through __index__ first, unlike plain single-element indexing
    (lst[MyInt(1)]), which already did.
    """
    interp = run_code(MYINT_CLASS + """
lst = [1, 2, 3, 4, 5]
r_both = lst[MyInt(1):MyInt(3)]
r_start_only = lst[MyInt(1):]
r_end_only = lst[:MyInt(2)]
r_str_slice = "hello world"[MyInt(0):MyInt(5)]
"""
    )
    assert interp.env.get("r_both") == [2, 3]
    assert interp.env.get("r_start_only") == [2, 3, 4, 5]
    assert interp.env.get("r_end_only") == [1, 2]
    assert interp.env.get("r_str_slice") == "hello"


def test_chr_accepts_dunder_index():
    interp = run_code(MYINT_CLASS + """
result = chr(MyInt(65))
"""
    )
    assert interp.env.get("result") == "A"


def test_slice_assignment_bounds_accept_dunder_index():
    """lst[MyInt(1):MyInt(3)] = [...] raised "Cannot assign to index:
    slice indices must be integers or None or have an __index__
    method" - slice bounds in an assignment target weren't dispatched
    through __index__ at all, unlike slice *reads* (fixed last cycle).
    """
    interp = run_code(MYINT_CLASS + """
lst = [10, 20, 30, 40, 50]
lst[MyInt(1):MyInt(3)] = [100, 200]
result = lst
"""
    )
    assert interp.env.get("result") == [10, 100, 200, 40, 50]


def test_del_slice_and_single_index_accept_dunder_index():
    interp = run_code(MYINT_CLASS + """
lst = [10, 20, 30, 40, 50]
del lst[MyInt(0)]
r_single = list(lst)
del lst[MyInt(0):MyInt(2)]
r_slice = list(lst)
"""
    )
    assert interp.env.get("r_single") == [20, 30, 40, 50]
    assert interp.env.get("r_slice") == [40, 50]


def test_zero_slice_step_raises_catchable_value_error():
    # Regression test: a zero slice step raised an untyped,
    # "Slice error: "-prefixed RuntimeErrorEL, so `except ValueError:`
    # (what real Python raises for e.g. [1,2,3][::0]) couldn't catch it
    # at all.
    interp = run_code("""
caught = ""
try:
    x = [1, 2, 3][::0]
except ValueError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "slice step cannot be zero"
