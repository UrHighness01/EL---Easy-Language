"""Regression test: itertools.chain.from_iterable(...) ("Left side of
'.' must be a module, class, or instance") wasn't reachable through the
default (non-EL_PURE_STDLIB) FFI-backed itertools module, despite real
Python exposing chain.from_iterable as an attribute of chain itself, not
a separate top-level function.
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


def test_chain_from_iterable_attribute(capsys):
    code = """
import itertools
print(list(itertools.chain.from_iterable([[1, 2], [3, 4]])))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["[1, 2, 3, 4]"]
