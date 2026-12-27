"""Regression test: ELInstance had no native Python-level __len__
bridge (unlike __getitem__/__setitem__/__iter__/__format__, which
already bridge to EL's own dunders) - real Python code calling
len(obj) directly on an ELInstance (e.g. bisect.bisect_right's own
`hi = len(a)`) crashed with "object of type 'ELInstance' has no
len()" even when the EL class defined __len__."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_bisect_on_custom_sequence():
    env = run("""
import bisect

class Seq:
    def __init__(items):
        self.items = items
    def __len__():
        return len(self.items)
    def __getitem__(i):
        return self.items[i]

s = Seq([1, 3, 5, 7])
r = bisect.bisect(s, 4)
""")
    assert env["r"] == 2


def test_plain_len_still_raises_typeerror_without_dunder():
    import pytest
    with pytest.raises(Exception):
        run("""
class NoLen:
    pass

r = len(NoLen())
""")
