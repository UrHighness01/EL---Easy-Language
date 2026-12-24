"""Regression tests for eval()/exec() builtins."""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_eval_expressions():
    interp = run("""
x = 5
r1 = eval("1 + 2 * 3")
r2 = eval("x * 2")
f = eval("lambda y: y + x")
r3 = f(3)
""")
    assert interp.env.get("r1") == 7
    assert interp.env.get("r2") == 10
    assert interp.env.get("r3") == 8


def test_exec_sets_variables_in_current_scope():
    interp = run("""
exec("z = 10")
""")
    assert interp.env.get("z") == 10


def test_exec_and_eval_with_custom_namespaces():
    interp = run("""
ns = {}
exec("a = 1\\nb = a + 1", ns)
r1 = ns["a"]
r2 = ns["b"]
r3 = eval("a + b", {"a": 2, "b": 3})
""")
    assert interp.env.get("r1") == 1
    assert interp.env.get("r2") == 2
    assert interp.env.get("r3") == 5
