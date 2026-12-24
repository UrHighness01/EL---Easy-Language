"""Regression test: passing a plain ELInstance whose class implements
__call__ (a class-based functor/predicate) as a `key=`/func= callback
into a native-Python-backed higher-order builtin (filter/map/sorted/
min/max/reduce, or into pure-EL itertools.starmap/accumulate) crashed
with "Value is not callable" - the shared _call1/_call2 FFI-call
helpers recognized Function/BuiltinFunction/ELClass/PythonFunction but
never a plain ELInstance with a __call__ dunder, even though a direct
EL call expression (`is_even(x)`) already dispatches __call__ fine.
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


def test_filter_with_callable_instance():
    interp = run_code("""
class IsEven:
    def __call__(x):
        return x % 2 == 0
is_even = IsEven()
r = list(filter(is_even, [1, 2, 3, 4]))
""")
    assert interp.env.get("r") == [2, 4]


def test_map_with_callable_instance():
    interp = run_code("""
class Double:
    def __call__(x):
        return x * 2
double = Double()
r = list(map(double, [1, 2, 3]))
""")
    assert interp.env.get("r") == [2, 4, 6]


def test_sorted_key_with_callable_instance():
    interp = run_code("""
class Negate:
    def __call__(x):
        return -x
negate = Negate()
r = sorted([1, 3, 2], key=negate)
""")
    assert interp.env.get("r") == [3, 2, 1]


def test_reduce_with_callable_instance():
    interp = run_code("""
from functools import reduce
class Adder:
    def __call__(a, b):
        return a + b
adder = Adder()
r = reduce(adder, [1, 2, 3, 4])
""")
    assert interp.env.get("r") == 10


def test_itertools_starmap_and_accumulate_with_callable_instance():
    interp = run_code("""
import itertools
class Adder:
    def __call__(a, b):
        return a + b
adder = Adder()
r1 = list(itertools.starmap(adder, [(1, 2), (3, 4)]))
r2 = list(itertools.accumulate([1, 2, 3, 4], adder))
""")
    assert interp.env.get("r1") == [3, 7]
    assert interp.env.get("r2") == [1, 3, 6, 10]
