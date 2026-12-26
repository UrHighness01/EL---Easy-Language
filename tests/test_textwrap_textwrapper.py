"""Regression test: textwrap.TextWrapper ("Attribute 'TextWrapper' not
found") wasn't implemented at all, despite real Python's textwrap
module exposing it for the common "configure once, wrap/fill many
times" usage.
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


def test_textwrapper_wrap_and_fill(capsys):
    code = """
import textwrap

tw = textwrap.TextWrapper(width=10)
print(tw.wrap("a long sentence to wrap here"))
print(tw.fill("a long sentence to wrap here"))
"""
    run_code(code)
    out = capsys.readouterr().out
    assert out == "['a long', 'sentence', 'to wrap', 'here']\na long\nsentence\nto wrap\nhere\n"
