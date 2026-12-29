"""except* must recurse into nested exception groups (CPython group split).

`except* ValueError` against
ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1)])])
must match the ValueError inside the inner group (rebuilt as
ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1)])])) and
leave the non-matching leaves as the remaining group. Previously EL only
matched top-level children, so a nested group was never matched and the
whole group propagated.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_except_star_matches_nested_group_leaf():
    env = run("""
r = null
try:
    raise ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1)])])
except* ValueError as e:
    r = [e.message, len(e.exceptions), e.exceptions[0].message]
""")
    assert env["r"] == ["eg", 1, "inner"]


def test_except_star_nested_group_remaining_leaf():
    env = run("""
r = []
try:
    try:
        raise ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1), TypeError(2)])])
    except* ValueError:
        r.append("V")
except ExceptionGroup as eg:
    r.append("rest:" + str(len(eg.exceptions)))
""")
    assert env["r"] == ["V", "rest:1"]


def test_except_star_nested_multiple_matching_leaves():
    env = run("""
r = null
try:
    raise ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1), ValueError(2)])])
except* ValueError as e:
    r = len(e.exceptions)
""")
    assert env["r"] == 1


def test_except_star_nested_async():
    env = run("""
import asyncio
r = null
async def main():
    try:
        raise ExceptionGroup("eg", [ExceptionGroup("inner", [ValueError(1)])])
    except* ValueError as e:
        return len(e.exceptions)
r = asyncio.run(main())
""")
    assert env["r"] == 1


def test_except_star_flat_group_still_works():
    env = run("""
r = []
try:
    raise ExceptionGroup("eg", [ValueError(1), TypeError(2)])
except* ValueError:
    r.append("V")
except* TypeError:
    r.append("T")
""")
    assert env["r"] == ["V", "T"]
