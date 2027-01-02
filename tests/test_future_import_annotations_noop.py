import textwrap

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(program)
    return interp


def test_future_import_annotations_is_a_noop_not_a_crash():
    # Real Python's `from __future__ import annotations` isn't a real,
    # filesystem-backed module - it's a compiler directive. EL doesn't
    # implement the stringified-annotations behavior it requests, but
    # the statement itself must not crash with "Module '__future__' not
    # found", since this is a common first line in real-world scripts.
    code = textwrap.dedent("""
    from __future__ import annotations

    def f(x: int) -> str:
        return "hi"

    result = f(1)
    """)
    interp = run_code(code)
    assert interp.env.get("result") == "hi"


def test_future_import_multiple_names_is_a_noop():
    code = textwrap.dedent("""
    from __future__ import annotations, division
    x = 1
    """)
    interp = run_code(code)
    assert interp.env.get("x") == 1
