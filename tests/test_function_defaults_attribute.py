"""Regression test: a function's __defaults__ attribute didn't exist
at all - `fn.__defaults__` crashed with an unrelated "Left side of '.'
must be a module, class, or instance" error instead of returning a
tuple of the trailing positional parameters' default values, matching
real Python.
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


def test_function_defaults_tuple():
    interp = run_code("""
def f(a, b="x", c=5):
    pass

result = f.__defaults__
""")
    assert interp.env.values["result"] == ("x", 5)


def test_function_with_no_defaults_is_null():
    interp = run_code("""
def f(a, b):
    pass

result = f.__defaults__
""")
    assert interp.env.values["result"] is None


def test_defaults_excludes_keyword_only_params():
    interp = run_code("""
def g(a, *, b=5, c=1):
    pass

result = g.__defaults__
""")
    assert interp.env.values["result"] is None


def test_kwdefaults_dict():
    interp = run_code("""
def g(a, *, b=5, c):
    pass

result = g.__kwdefaults__
""")
    assert interp.env.values["result"] == {"b": 5}


def test_kwdefaults_null_when_no_keyword_only_defaults():
    interp = run_code("""
def f(a, b=5):
    pass

result = f.__kwdefaults__
""")
    assert interp.env.values["result"] is None


def test_function_module_is_main_not_leaked_internal():
    interp = run_code("""
def f():
    pass

result = f.__module__
""")
    assert interp.env.values["result"] == "__main__"
