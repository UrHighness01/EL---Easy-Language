"""C3 MRO conflict raises TypeError with CPython's message.

An inconsistent MRO (e.g. class E(C, D) where C(A, B) and D(B, A)) must
raise TypeError catchable by `except TypeError:` with the message
"Cannot create a consistent method resolution order (MRO) for bases A, B".
Previously EL raised an untagged RuntimeErrorEL("Cannot create a
consistent MRO"), so `except TypeError:` did not match.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


CONFLICT = """
class A: pass
class B: pass
class C(A, B): pass
class D(B, A): pass
"""


def test_mro_conflict_raises_type_error():
    env = run(CONFLICT + """
r = "none"
try:
    class E(C, D): pass
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_mro_conflict_message_matches_cpython():
    env = run(CONFLICT + """
try:
    class E(C, D): pass
except TypeError as e:
    r = str(e)
""")
    assert env["r"] == (
        "Cannot create a consistent method resolution order (MRO) for bases A, B"
    )


def test_consistent_diamond_mro_still_works():
    env = run("""
class A: pass
class B(A): pass
class C(A): pass
class D(B, C): pass
r = [c.__name__ for c in D.__mro__]
""")
    assert env["r"] == ["D", "B", "C", "A", "object"]
