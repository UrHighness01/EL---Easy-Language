import textwrap
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    interp = Interpreter()
    interp.exec(prog)
    return interp


def test_bin():
    interp = run("r = bin(5)\n")
    assert interp.env.get('r') == "0b101"


def test_hex():
    interp = run("r = hex(255)\n")
    assert interp.env.get('r') == "0xff"


def test_oct():
    interp = run("r = oct(8)\n")
    assert interp.env.get('r') == "0o10"


def test_frozenset_from_list():
    interp = run("r = frozenset([1, 2, 2, 3])\n")
    assert interp.env.get('r') == frozenset([1, 2, 3])


def test_frozenset_empty():
    interp = run("r = frozenset()\n")
    assert interp.env.get('r') == frozenset()


def test_frozenset_type_name():
    interp = run("""
    r = type(frozenset([1, 2]))
    """)
    assert interp.env.get('r') == "frozenset"
