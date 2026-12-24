"""Regression tests for functools gaps found while probing:

1. functools.cached_property wasn't implemented at all ("Attribute
   'cached_property' not found").

2. functools.cmp_to_key wasn't implemented at all, and the deeper bug
   it exposed: passing an ELClass (not a plain Function) as a `key=`
   callback into a native-Python-backed builtin (sorted/min/max/
   reduce) crashed with "ELClass.__call__() missing 1 required
   positional argument: 'args'" - the shared _call1/_call2 FFI-call
   helpers checked for Function/BuiltinFunction/PythonFunction but
   never ELClass, so calling the class (as cmp_to_key's returned key
   class) fell through to a plain 1-arg Python call instead of EL's
   (interp, args) convention.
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


def test_cached_property_caches_after_first_access():
    interp = run_code("""
import functools
calls = [0]
class Foo:
    def __init__(v):
        self._v = v
    @functools.cached_property
    def expensive():
        calls[0] += 1
        return self._v * 2

f = Foo(5)
r1 = f.expensive
r2 = f.expensive
call_count = calls[0]
""")
    assert interp.env.get("r1") == 10
    assert interp.env.get("r2") == 10
    assert interp.env.get("call_count") == 1


def test_cmp_to_key_with_sorted():
    interp = run_code("""
import functools
key_cls = functools.cmp_to_key(lambda a, b: a - b)
r = sorted([3, 1, 2], key=key_cls)
""")
    assert interp.env.get("r") == [1, 2, 3]


def test_cmp_to_key_reverse_comparator():
    interp = run_code("""
import functools
key_cls = functools.cmp_to_key(lambda a, b: b - a)
r = sorted([3, 1, 2], key=key_cls)
""")
    assert interp.env.get("r") == [3, 2, 1]
