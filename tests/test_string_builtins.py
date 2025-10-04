from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    interp = Interpreter()
    interp.current_file_name = "<test>"
    toks = Lexer(code).lex()
    prog = Parser(toks).parse()
    interp.exec(prog)
    return interp


def test_replace_and_strip():
    code = """
a = replace("hello world", "world", "EL")
b = strip("  hi  ")
c = lstrip("  hi  ")
d = rstrip("  hi  ")
"""
    interp = run(code)
    assert interp.env.get("a") == "hello EL"
    assert interp.env.get("b") == "hi"
    assert interp.env.get("c") == "hi  "
    assert interp.env.get("d") == "  hi"


def test_find_and_count():
    code = """
a = find("banana", "na")
b = count("banana", "na")
"""
    interp = run(code)
    assert interp.env.get("a") == 2
    assert interp.env.get("b") == 2
