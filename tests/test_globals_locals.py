"""Regression tests for globals()/locals() builtins."""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp


def test_globals_returns_live_module_dict():
    interp = run("""
gx = 1
def set_gz():
    globals()["gz"] = 99
set_gz()
found = "gx" in globals()
r = globals()["gz"]
""")
    assert interp.env.get("found") is True
    assert interp.env.get("r") == 99
    assert interp.env.get("gz") == 99


def test_locals_inside_function():
    interp = run("""
def f():
    ly = 2
    return locals()
r = f()
""")
    r = interp.env.get("r")
    assert r["ly"] == 2
    # a function's local variable doesn't leak into the module scope
    assert "ly" not in interp.env.values
