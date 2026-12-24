"""Tests for except* and async-with raw-exception handling in async functions.

Regression coverage:
- exec_stmt_async's TryExcept branch never handled stmt.except_star_handlers,
  so `except*` clauses inside an async function were silently ignored and
  the exception group propagated unhandled.
- async with's body only handled UserExceptionEL and control-flow signals;
  a raw Python exception (e.g. 1/0 -> RuntimeErrorEL) bypassed __aexit__
  entirely, unlike the sync With implementation.
"""
from __future__ import annotations
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_except_star_in_async_function():
    code = """
async def main():
    order = []
    try:
        raise ExceptionGroup("g", [ValueError("a"), TypeError("b")])
    except* ValueError as eg:
        order.append("value")
    except* TypeError as eg:
        order.append("type")
    return order

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == ["value", "type"]


def test_except_star_remaining_group_propagates_async():
    code = """
async def main():
    order = []
    try:
        try:
            raise ExceptionGroup("g", [ValueError("a"), TypeError("b")])
        except* ValueError as eg:
            order.append("value")
    except ExceptionGroup:
        order.append("remaining group")
    finally:
        order.append("finally")
    return order

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("result") == ["value", "remaining group", "finally"]


def test_async_with_calls_aexit_on_raw_python_exception():
    code = """
class ACM:
    async def __aenter__():
        return 1
    async def __aexit__(exc_type, exc_val, tb):
        order.append("exit:" + str(exc_type is not null))
        return false

order = []

async def main():
    try:
        async with ACM():
            x = 1 / 0
    except Exception:
        order.append("propagated")

result = await main()
"""
    interp = run_code(code)
    assert interp.env.get("order") == ["exit:True", "propagated"]
