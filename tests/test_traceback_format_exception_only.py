"""Regression test: traceback.format_exception_only()/print_exception()
("Attribute 'format_exception_only' not found") weren't exported at
all, despite real Python's traceback module exposing both.
format_exception_only() needs no traceback object at all (just the
exception type + message), unlike format_exception() - useful since
EL's own raised values aren't real Python exception objects with a
native __traceback__, but an FFI-raised exception (e.g. int("x")) is a
real one here, via the same el_pytype bridging RuntimeErrorEL uses
elsewhere.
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


def test_format_exception_only_for_ffi_raised_exception(capsys):
    code = """
import traceback

try:
    int("notanumber")
except ValueError as e:
    lines = traceback.format_exception_only(type(e), e)
    print(any("invalid literal" in l for l in lines))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True"]
