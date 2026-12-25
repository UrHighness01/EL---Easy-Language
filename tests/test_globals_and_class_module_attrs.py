"""Regression test: fn.__globals__ and a class's __module__/__qualname__
didn't exist at all - each crashed with an unrelated "Left side of '.'
must be a module, class, or instance" / "Attribute '...' not found"
error instead of returning something matching real Python's shape.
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


def test_function_globals_is_interpreter_globals():
    interp = run_code("""
top_level = 42

def f():
    pass

result = f.__globals__
""")
    assert interp.env.values["result"] is interp.globals.values
    assert interp.env.values["result"]["top_level"] == 42


def test_class_module_defaults_to_main():
    interp = run_code("""
class A:
    pass

result = A.__module__
""")
    assert interp.env.values["result"] == "__main__"


def test_class_qualname_defaults_to_name():
    interp = run_code("""
class A:
    pass

result = A.__qualname__
""")
    assert interp.env.values["result"] == "A"
