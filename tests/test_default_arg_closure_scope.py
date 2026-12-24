"""Regression test: a default-parameter expression referencing an
outer variable (most commonly a loop variable, e.g. `def make(i=i):`
inside a `for i in range(n):` loop - the standard idiom for capturing
each iteration's value instead of the classic late-binding closure
gotcha) raised "Undefined variable 'i'" once the function was called
from a different scope than the one it was defined in, even the very
next line (e.g. from inside a list comprehension).

Default expressions were evaluated lazily against whatever environment
happened to be active at *call* time, instead of the function's
closure (its definition-time scope) - matching Python, which evaluates
default values once, when the def statement itself runs.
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


def test_default_arg_captures_loop_variable_per_iteration():
    interp = run_code("""
funcs = []
for i in range(3):
    def make(i=i):
        return i * 10
    funcs.append(make)
results = [f() for f in funcs]
""")
    assert interp.env.get("results") == [0, 10, 20]


def test_default_arg_captures_loop_variable_in_lambda():
    interp = run_code("""
funcs = []
for i in range(3):
    funcs.append(lambda i=i: i * 10)
results = [f() for f in funcs]
""")
    assert interp.env.get("results") == [0, 10, 20]


def test_default_arg_still_evaluated_against_defining_scope_globals():
    interp = run_code("""
x = 5
def f(a=x):
    return a
x = 999
result = f()
""")
    # Python evaluates the default once, at def time, so later
    # reassigning the outer `x` must not affect subsequent calls.
    assert interp.env.get("result") == 5


def test_default_arg_in_generator_function_closure():
    interp = run_code("""
gens = []
for i in range(3):
    def g(i=i):
        yield i * 10
    gens.append(g)
results = [list(gen())[0] for gen in gens]
""")
    assert interp.env.get("results") == [0, 10, 20]


def test_plain_default_args_still_work():
    interp = run_code("""
def f(a=1, b=2):
    return a + b
r1 = f()
r2 = f(10)
r3 = f(10, 20)
""")
    assert interp.env.get("r1") == 3
    assert interp.env.get("r2") == 12
    assert interp.env.get("r3") == 30
