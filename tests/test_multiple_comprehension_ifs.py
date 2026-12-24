"""Regression test: a comprehension (list/dict/set/generator, sync or
async, main clause or an extra 'for' clause) with more than one 'if'
condition chained back-to-back (`for x in y if a if b`) raised "Expected
']'/'}' to close comprehension" - only a single 'if' per clause was ever
parsed; a second bare 'if' right after the first wasn't recognized at
all, since the extra-clause loop only looks for 'for'/'async for'.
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


def test_list_comprehension_multiple_ifs():
    interp = run_code("r = [x for x in range(10) if x % 2 == 0 if x > 2]")
    assert interp.env.get("r") == [4, 6, 8]


def test_dict_comprehension_multiple_ifs():
    interp = run_code("r = {x: x * x for x in range(10) if x % 2 == 0 if x > 2}")
    assert interp.env.get("r") == {4: 16, 6: 36, 8: 64}


def test_set_comprehension_multiple_ifs():
    interp = run_code("r = {x for x in range(10) if x % 2 == 0 if x > 2}")
    assert interp.env.get("r") == {4, 6, 8}


def test_generator_expression_multiple_ifs():
    interp = run_code("r = list(x for x in range(10) if x % 2 == 0 if x > 2)")
    assert interp.env.get("r") == [4, 6, 8]


def test_multiple_ifs_on_an_extra_for_clause():
    interp = run_code("""
r = [x * y for x in range(3) for y in range(3) if x > 0 if y > 0]
""")
    assert interp.env.get("r") == [1, 2, 2, 4]


def test_three_chained_ifs():
    interp = run_code("r = [x for x in range(20) if x > 2 if x < 15 if x % 3 == 0]")
    assert interp.env.get("r") == [3, 6, 9, 12]


def test_async_comprehension_multiple_ifs():
    interp = run_code("""
import asyncio
async def agen():
    for i in range(10):
        yield i

async def main():
    return [x async for x in agen() if x % 2 == 0 if x > 2]

r = asyncio.run(main())
""")
    assert interp.env.get("r") == [4, 6, 8]
