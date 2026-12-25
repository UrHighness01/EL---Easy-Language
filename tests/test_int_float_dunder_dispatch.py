"""Regression test: the int()/float() builtins must dispatch __int__/
__float__ (and __index__ as a fallback) on ELInstance, mirroring the
already-correct dunder dispatch for bool()/str()."""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_float_dispatches_dunder_float():
    interp = run_code("""
class Half:
    def __float__():
        return 0.5

result = float(Half())
""")
    assert interp.env.get("result") == 0.5


def test_int_dispatches_dunder_int():
    interp = run_code("""
class Answer:
    def __int__():
        return 42

result = int(Answer())
""")
    assert interp.env.get("result") == 42


def test_int_falls_back_to_dunder_index():
    interp = run_code("""
class Idx:
    def __index__():
        return 7

result = int(Idx())
""")
    assert interp.env.get("result") == 7


def test_int_float_still_work_for_plain_values():
    interp = run_code("""
a = int("5")
b = float("2.5")
c = int()
d = float()
""")
    assert interp.env.get("a") == 5
    assert interp.env.get("b") == 2.5
    assert interp.env.get("c") == 0
    assert interp.env.get("d") == 0.0


def test_builtin_type_wrapper_repr_matches_python():
    # Regression: wrapping int/float as a dunder-dispatching
    # BuiltinFunction (to fix __int__/__float__ dispatch) changed their
    # repr from "<class 'int'>" to "<built-in function int>", which is
    # wrong/confusing wherever the type itself gets printed or
    # stringified (e.g. inside an f-string, or via a custom
    # __class_getitem__ printing its subscript argument).
    interp = run_code("""
r_int = str(int)
r_float = str(float)
""")
    assert interp.env.get("r_int") == "<class 'int'>"
    assert interp.env.get("r_float") == "<class 'float'>"


def test_int_requires_int_return_from_dunder():
    # Regression test: int() called int(r) directly on whatever
    # __int__/__index__ returned, raising int()'s own ValueError for a
    # non-numeric string, uncaught/untagged, instead of real Python's
    # catchable TypeError ("__int__ returned non-int (type str)").
    interp = run_code("""
class BadInt:
    def __int__():
        return "nope"

caught = ""
try:
    int(BadInt())
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "__int__ returned non-int (type str)"


def test_float_requires_float_return_from_dunder():
    interp = run_code("""
class BadFloat:
    def __float__():
        return "nope"

caught = ""
try:
    float(BadFloat())
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "BadFloat.__float__ returned non-float (type str)"
