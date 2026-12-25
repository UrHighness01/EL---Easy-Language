"""Regression test: `match` is only a statement-starting soft keyword in
real Python (contextual on 'match EXPR:' with 'case' blocks following),
but EL's lexer always tokenized it as the hard-reserved TokenType.MATCH -
so `def match(...):` (e.g. to implement pathlib.Path.match()) unconditionally
failed to parse with "Expected function name", even outside any
match-statement context.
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


def test_method_named_match_parses_and_runs():
    code = """
class A:
    def match(x):
        return x * 2

a = A()
r = a.match(5)
"""
    interp = run_code(code)
    assert interp.env.get('r') == 10


def test_toplevel_function_named_match():
    code = """
def match(x):
    return x + 1

r = match(1)
"""
    interp = run_code(code)
    assert interp.env.get('r') == 2


def test_method_and_function_named_case():
    # Same soft-keyword issue as 'match': CASE is only ever consumed
    # inside a match statement's own case-block loop, so using it as a
    # plain function/method name elsewhere is unambiguous.
    code = """
def case(x):
    return x + 1

class A:
    def case(x):
        return x * 3

a = A()
r1 = case(5)
r2 = a.case(2)
"""
    interp = run_code(code)
    assert interp.env.get('r1') == 6
    assert interp.env.get('r2') == 6


def test_match_statement_still_works():
    code = """
def describe(x):
    match x:
        case 1:
            return "one"
        case _:
            return "other"

r1 = describe(1)
r2 = describe(2)
"""
    interp = run_code(code)
    assert interp.env.get('r1') == "one"
    assert interp.env.get('r2') == "other"
