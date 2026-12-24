"""Regression test: __aexit__'s exc_type argument must be the actual
exception type (matching `is ValueError`, etc.), not the Python-internal
representation's own type (e.g. the literal string 'dict', which is what
builtin EL exceptions are represented as internally)."""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_aexit_exc_type_matches_builtin_exception_class():
    code = """
class Suppressor:
    async def __aenter__():
        return self
    async def __aexit__(exc_type, exc_val, exc_tb):
        if exc_type is ValueError:
            return true
        return false

async def main():
    async with Suppressor():
        raise ValueError("boom")
    return "survived"

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == "survived"


def test_aexit_does_not_suppress_mismatched_exception():
    code = """
class Suppressor:
    async def __aenter__():
        return self
    async def __aexit__(exc_type, exc_val, exc_tb):
        if exc_type is ValueError:
            return true
        return false

async def main():
    caught = false
    try:
        async with Suppressor():
            raise TypeError("nope")
    except TypeError:
        caught = true
    return caught

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") is True
