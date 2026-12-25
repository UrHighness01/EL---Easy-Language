"""Regression test: the default (FFI-backed, non EL_PURE_STDLIB)
functools.total_ordering delegated straight to real CPython's own
functools.total_ordering, which inspects a class via plain Python
attribute access (getattr(cls, op, None) is not getattr(object, op,
None)) - meaningless for an ELClass, whose EL-level methods live in
its own `.attrs` dict, not as real Python attributes of the ELClass
dataclass. Calling it on an ELClass silently produced broken ordering
methods (e.g. deriving __lt__ from __le__+__eq__ gave wrong results)
instead of erroring or working correctly, even though the pure_stdlib
implementation (opted into via EL_PURE_STDLIB=1) already handled this
correctly in EL terms.
"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str, monkeypatch):
    # Explicitly use the *default* (non-pure) functools module - the one
    # this regression is about.
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_total_ordering_from_lt_and_eq_default_functools(monkeypatch):
    env = run("""
import functools

@functools.total_ordering
class Ord:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __lt__(other):
        return self.v < other.v

a, b = Ord(1), Ord(2)
result = (a < b, a <= b, a > b, a >= b, a == b)
""", monkeypatch)
    assert env["result"] == (True, True, False, False, False)


def test_total_ordering_from_le_and_eq_default_functools(monkeypatch):
    env = run("""
import functools

@functools.total_ordering
class Ord:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __le__(other):
        return self.v <= other.v

c, d = Ord(5), Ord(3)
result = (c < d, c <= d, c > d, c >= d)
""", monkeypatch)
    assert env["result"] == (False, False, True, True)


def test_total_ordering_from_gt_and_eq_default_functools(monkeypatch):
    env = run("""
import functools

@functools.total_ordering
class Ord:
    def __init__(v):
        self.v = v
    def __eq__(other):
        return self.v == other.v
    def __gt__(other):
        return self.v > other.v

a, b = Ord(3), Ord(1)
result = (a < b, a <= b, a > b, a >= b)
""", monkeypatch)
    assert env["result"] == (False, False, True, True)
