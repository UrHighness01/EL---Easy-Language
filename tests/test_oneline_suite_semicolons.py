"""Single-line compound suites with ';'-separated statements.

Python's simple_stmts rule allows `def f(): a = 1; return a` /
`if x: a = 1; b = 2` - the semicolon-separated simple statements after a
compound header's ':' all belong to that compound statement's body.

Before the fix, `_suite()` parsed only ONE statement for the single-line
form, leaving the rest (`return a`) to be parsed as a following statement
in the enclosing (module) block.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_oneline_def_multiple_statements():
    env = run("""
def f(): a = 1; return a
r = f()
""")
    assert env["r"] == 1


def test_oneline_if_multiple_statements():
    env = run("""
r = []
if true: r.append(1); r.append(2)
""")
    assert env["r"] == [1, 2]


def test_oneline_for_multiple_statements():
    env = run("""
r = []
for i in range(2): r.append(i); r.append(i * 10)
""")
    assert env["r"] == [0, 0, 1, 10]


def test_oneline_while_multiple_statements():
    env = run("""
i = 0
while i < 2: i += 1; r = i
""")
    assert env["r"] == 2


def test_oneline_trailing_semicolon():
    env = run("""
def f(): return 5;
r = f()
""")
    assert env["r"] == 5


def test_oneline_method_multiple_statements():
    env = run("""
class C:
    def __init__(x): self.x = x; self.y = 2
    def get(): return self.x + self.y
r = C(5).get()
""")
    assert env["r"] == 7


def test_oneline_suite_followed_by_next_line_statement():
    env = run("""
r = []
if true: r.append(1); r.append(2)
r.append(3)
""")
    assert env["r"] == [1, 2, 3]
