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


def test_ascii_constants():
    interp = run("""
    import string
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    digits = string.digits
    """)
    assert interp.env.get('lower') == "abcdefghijklmnopqrstuvwxyz"
    assert interp.env.get('upper') == "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    assert interp.env.get('digits') == "0123456789"


def test_punctuation_and_whitespace():
    interp = run("""
    import string
    p = string.punctuation
    w = string.whitespace
    """)
    assert "!" in interp.env.get('p')
    assert " " in interp.env.get('w')


def test_capwords():
    interp = run("""
    import string
    r = string.capwords("hello world")
    """)
    assert interp.env.get('r') == "Hello World"


def test_template_substitute():
    # Regression test: string.Template was entirely missing.
    interp = run("""
    import string
    r = string.Template("$name is $age").substitute(name="Bob", age=30)
    """)
    assert interp.env.get('r') == "Bob is 30"
