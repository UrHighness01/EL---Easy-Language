"""Regression test: EL had no `compile()` builtin at all (Undefined
variable 'compile'), even though eval()/exec() already existed. Since
EL's eval()/exec() just re-lex/parse their string `source` each time
rather than working with real bytecode, compile() is a thin code-object
stand-in (el.builtins._CompiledCode) remembering source/filename/mode
for eval()/exec() to unwrap - with the same mode-mismatch validation
CPython does (a code object compiled with mode='eval' can't be exec()'d
and vice versa).
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_compile_exec_mode_runs_statements():
    env = run("""
code = compile("x = 1 + 1", "<string>", "exec")
ns = {}
exec(code, ns)
r = ns["x"]
""")
    assert env["r"] == 2


def test_compile_eval_mode_evaluates_expression():
    env = run("""
code = compile("1 + 2", "<string>", "eval")
r = eval(code)
""")
    assert env["r"] == 3


def test_exec_mode_code_object_rejected_by_eval():
    env = run("""
code = compile("x = 1", "<string>", "exec")
try:
    eval(code)
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_eval_mode_code_object_rejected_by_exec():
    env = run("""
code = compile("1 + 1", "<string>", "eval")
try:
    exec(code)
    r = "no error"
except TypeError:
    r = "TypeError"
""")
    assert env["r"] == "TypeError"


def test_compile_invalid_mode_raises_value_error():
    env = run("""
try:
    compile("x = 1", "<string>", "bogus")
    r = "no error"
except ValueError:
    r = "ValueError"
""")
    assert env["r"] == "ValueError"
