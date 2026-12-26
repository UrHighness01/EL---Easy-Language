"""Regression test: contextvars.Context.run() didn't isolate ContextVar
mutations made inside it - a var.set() call inside ctx.run(fn) leaked
out to the caller's own view of the variable, instead of reverting once
run() returned, as real Python's Context.run() does.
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


def test_context_run_does_not_leak_var_mutations(capsys):
    code = """
import contextvars

var = contextvars.ContextVar("x")
var.set("in main")
ctx = contextvars.copy_context()

def check():
    print(var.get())
    var.set("in ctx")
    print(var.get())

ctx.run(check)
print(var.get())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["in main", "in ctx", "in main"]
