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


def test_maketrans_single_char_map():
    interp = run("""
    t = maketrans("a", "x")
    r = translate("abc", t)
    """)
    assert interp.env.get('r') == "xbc"


def test_maketrans_multi_char_map():
    interp = run("""
    t = maketrans("abc", "xyz")
    r = translate("cab", t)
    """)
    assert interp.env.get('r') == "zxy"


def test_maketrans_with_delete_chars():
    interp = run("""
    t = maketrans("a", "x", "c")
    r = translate("abc", t)
    """)
    assert interp.env.get('r') == "xb"


def test_maketrans_from_dict():
    interp = run("""
    t = maketrans({97: 120})
    r = translate("abc", t)
    """)
    assert interp.env.get('r') == "xbc"
