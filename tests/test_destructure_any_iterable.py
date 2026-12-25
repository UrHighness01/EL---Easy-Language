"""Regression test: `a, b = x` (DestructureAssign) only accepted a
plain list/tuple on the right-hand side (or an ELInstance via a
special case), raising "Right side of destructuring must be list or
tuple" for anything else. Real Python's destructuring accepts any
iterable - a dict (iterating its keys), a string, a set, or a custom
object defining __iter__ - and for a genuinely non-iterable value
raises a catchable TypeError ("cannot unpack non-iterable <type>
object"), not an untyped, uncatchable error.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_destructure_from_dict_iterates_keys():
    interp = run("""
x = {1: "a", 2: "b"}
y, z = x
""")
    assert interp.env.get("y") == 1
    assert interp.env.get("z") == 2


def test_destructure_from_string():
    interp = run("""
a, b, c = "xyz"
""")
    assert (interp.env.get("a"), interp.env.get("b"), interp.env.get("c")) == ("x", "y", "z")


def test_destructure_from_set():
    interp = run("""
s = {1, 2}
a, b = sorted(s)
""")
    assert (interp.env.get("a"), interp.env.get("b")) == (1, 2)


def test_destructure_non_iterable_raises_catchable_type_error():
    interp = run("""
caught = ""
try:
    a, b = 5
except TypeError as e:
    caught = str(e)
""")
    assert interp.env.get("caught") == "cannot unpack non-iterable int object"


def test_destructure_custom_iterable_still_works():
    interp = run("""
class R:
    def __iter__():
        return iter([10, 20])

p, q = R()
""")
    assert (interp.env.get("p"), interp.env.get("q")) == (10, 20)


def test_nested_tuple_pattern_destructure_from_dict():
    # Regression test: the same "only list/tuple" restriction existed
    # separately in _bind_pattern (used for nested tuple-pattern
    # targets, e.g. `(a, b), c = ...` or a for-loop's `for (x, y), n in
    # ...`), not just the top-level DestructureAssign case fixed above.
    interp = run("""
(a, b), c = ({1: 2, 3: 4}, "z")
""")
    assert interp.env.get("a") == 1
    assert interp.env.get("b") == 3
    assert interp.env.get("c") == "z"
