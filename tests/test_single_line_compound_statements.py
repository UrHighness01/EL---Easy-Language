"""Regression test: Python's single-line compound-statement form
(`if x: y = 1`, `def f(): pass`, `class C: pass`, `while x: y()`,
`for i in it: f(i)`, `try: ...` etc. with the body on the same line as
the header) was entirely unsupported - the parser unconditionally
required a NEWLINE + INDENT after every ':', so `def f(): pass` raised
a hard parse error ("Expected newline after ':'") instead of parsing.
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


def test_single_line_if_elif_else():
    interp = run_code("""
x = 5
if x > 10: result = "big"
elif x > 3: result = "mid"
else: result = "small"
""")
    assert interp.env.values["result"] == "mid"


def test_single_line_def_and_class():
    interp = run_code("""
def f(x): return x + 1

class C:
    def m(): return 42

r1 = f(5)
r2 = C().m()
""")
    assert interp.env.values["r1"] == 6
    assert interp.env.values["r2"] == 42


def test_single_line_class_pass():
    interp = run_code("""
class Empty: pass
ok = isinstance(Empty(), Empty)
""")
    assert interp.env.values["ok"] is True


def test_single_line_while_and_for():
    interp = run_code("""
i = 0
while i < 3: i += 1

total = 0
for x in range(4): total += x
""")
    assert interp.env.values["i"] == 3
    assert interp.env.values["total"] == 6


def test_single_line_try_except_finally():
    interp = run_code("""
log = []
try: 1 / 0
except ZeroDivisionError: log.append("caught")
finally: log.append("done")
""")
    assert interp.env.values["log"] == ["caught", "done"]


def test_single_line_with():
    interp = run_code("""
import contextlib
with contextlib.suppress(ValueError): raise ValueError("x")
ok = true
""")
    assert interp.env.values["ok"] is True


def test_multiline_blocks_still_work_unchanged():
    interp = run_code("""
def f(x):
    if x > 0:
        return "positive"
    else:
        return "non-positive"

r = f(5)
""")
    assert interp.env.values["r"] == "positive"
