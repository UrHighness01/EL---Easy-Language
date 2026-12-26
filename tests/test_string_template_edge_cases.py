"""Regression tests for el/pure_stdlib/string.el's Template class:
1. A trailing/dangling delimiter not followed by '$', '{', or an
   identifier start was silently treated as literal text instead of
   making is_valid()/substitute() report it as invalid, like real
   Python's Template does.
2. Template.delimiter was hardcoded to "$" - a subclass overriding
   `delimiter` (a documented, supported customization point) had no
   effect at all.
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


def test_dangling_delimiter_is_invalid():
    code = """
import string
t = string.Template("cost: $5")
valid = t.is_valid()
"""
    interp = run_code(code)
    assert interp.env.get('valid') is False


def test_dangling_delimiter_raises_on_substitute():
    code = """
import string
t = string.Template("$")
caught = false
try:
    t.substitute()
except ValueError:
    caught = true
"""
    interp = run_code(code)
    assert interp.env.get('caught') is True


def test_custom_delimiter_subclass():
    code = """
import string

class PercentTemplate(string.Template):
    delimiter = "%"

mt = PercentTemplate("%name is %age")
r = mt.substitute(name="x", age=1)
"""
    interp = run_code(code)
    assert interp.env.get('r') == "x is 1"
