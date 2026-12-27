"""Regression test: random.choice/choices/sample (FFI side) crashed
with "object of type 'ELInstance' has no len()" on a custom sequence
ELInstance (one implementing __len__/__getitem__ rather than being a
plain list/tuple/str), since real Python's random module calls
len()/indexing directly on the argument. The pure overlay already
worked correctly via EL's own iteration protocol."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


SEQ_CLASS = """
class Seq:
    def __init__():
        self.data = [10, 20, 30, 40]
    def __len__():
        return len(self.data)
    def __getitem__(i):
        return self.data[i]

s = Seq()
"""


def test_choice_on_custom_sequence(monkeypatch):
    env = run(SEQ_CLASS + """
import random
r = random.choice(s)
""", monkeypatch)
    assert env["r"] in (10, 20, 30, 40)


def test_sample_on_custom_sequence(monkeypatch):
    env = run(SEQ_CLASS + """
import random
r = random.sample(s, 2)
""", monkeypatch)
    assert len(env["r"]) == 2
    assert all(v in (10, 20, 30, 40) for v in env["r"])


def test_choices_on_custom_sequence(monkeypatch):
    env = run(SEQ_CLASS + """
import random
r = random.choices(s, k=3)
""", monkeypatch)
    assert len(env["r"]) == 3
    assert all(v in (10, 20, 30, 40) for v in env["r"])
