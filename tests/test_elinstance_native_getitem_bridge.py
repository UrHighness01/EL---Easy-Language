"""Regression test: ELInstance had no native Python __getitem__, so
any real Python API that subscripts an EL object directly (not via
EL's own `obj[key]` syntax, which already dispatches through
eval_expr's Binary 'index' handling) - e.g. str.format_map(mapping)
doing `mapping[key]` internally - crashed with "'ELInstance' object is
not subscriptable" even when the EL class defines __getitem__.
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


def test_format_map_with_custom_getitem_object():
    code = """
class FormatMapping:
    def __getitem__(key):
        return "<" + key + ">"

r = "{missing}".format_map(FormatMapping())
"""
    interp = run_code(code)
    assert interp.env.get('r') == "<missing>"


def test_getitem_bridge_raises_when_no_dunder_defined():
    code = """
class NoGetitem:
    pass

caught = false
try:
    "{x}".format_map(NoGetitem())
except TypeError:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get('caught') is True
