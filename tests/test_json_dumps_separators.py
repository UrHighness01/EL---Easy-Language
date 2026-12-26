"""Regression test: json.dumps()/dump()'s separators= keyword argument
was entirely missing from el/pure_stdlib/json.el - passing it raised
"Unexpected keyword args: separators" instead of customizing the
item/key separators like real Python's json.dumps does.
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


def test_dumps_list_with_compact_separators():
    code = """
import json
r = json.dumps([1, 2, 3], separators=(",", ":"))
"""
    interp = run_code(code)
    assert interp.env.get('r') == "[1,2,3]"


def test_dumps_dict_with_compact_separators():
    code = """
import json
r = json.dumps({"a": 1, "b": 2}, separators=(",", ":"))
"""
    interp = run_code(code)
    assert interp.env.get('r') == '{"a":1,"b":2}'


def test_dumps_without_separators_still_uses_default():
    code = """
import json
r = json.dumps([1, 2, 3])
"""
    interp = run_code(code)
    assert interp.env.get('r') == "[1, 2, 3]"
