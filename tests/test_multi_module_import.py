"""Regression test: `import a, b` (comma-separated multiple modules in
one import statement) raised "Unexpected token COMMA" - the parser
only ever parsed a single module name per `import` statement.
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


def test_two_modules():
    interp = run_code("""
import os, sys
r_os = os.getcwd() is not null
r_sys = sys.maxsize > 0
""")
    assert interp.env.get("r_os") is True
    assert interp.env.get("r_sys") is True


def test_three_modules_with_alias_and_dotted():
    interp = run_code("""
import os, sys as s, itertools
r1 = os.getcwd() is not null
r2 = s.maxsize > 0
r3 = list(itertools.chain([1], [2]))
""")
    assert interp.env.get("r1") is True
    assert interp.env.get("r2") is True
    assert interp.env.get("r3") == [1, 2]


def test_multi_import_inside_function():
    interp = run_code("""
def f():
    import math, json
    return (math.pi, json.dumps({"a": 1}))
r = f()
""")
    pi, dumped = interp.env.get("r")
    assert abs(pi - 3.141592653589793) < 1e-12
    assert dumped == '{"a": 1}'


def test_single_module_import_still_works():
    interp = run_code("""
import os
r = os.getcwd() is not null
""")
    assert interp.env.get("r") is True
