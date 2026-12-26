"""Regression test: pprint.PrettyPrinter/isreadable/isrecursive were
entirely missing from el/pure_stdlib/pprint.el - only the module-level
pformat()/pprint() functions existed. Also covers the name-shadowing
trap (PrettyPrinter's own pformat()/isreadable()/isrecursive() methods
would otherwise shadow the module-level functions of the same name).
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


def test_prettyprinter_pformat():
    code = """
import pprint
pp = pprint.PrettyPrinter(indent=2, width=80)
r = pp.pformat({"b": 2, "a": 1})
"""
    interp = run_code(code)
    assert interp.env.get('r') == "{'a': 1, 'b': 2}"


def test_isreadable_and_isrecursive():
    code = """
import pprint
r1 = pprint.isreadable({"a": 1, "b": [1, 2, 3]})
r2 = pprint.isrecursive({"a": 1})
pp = pprint.PrettyPrinter()
r3 = pp.isreadable([1, 2, 3])
r4 = pp.isrecursive([1, 2, 3])
"""
    interp = run_code(code)
    assert interp.env.get('r1') is True
    assert interp.env.get('r2') is False
    assert interp.env.get('r3') is True
    assert interp.env.get('r4') is False
