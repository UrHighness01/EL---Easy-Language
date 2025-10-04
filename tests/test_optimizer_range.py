import textwrap
from el.optimizer import optimize_block
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_opt(src: str):
    code = textwrap.dedent(src).lstrip('\n')
    prog = Parser(Lexer(code).lex()).parse()
    opt = optimize_block(prog)
    interp = Interpreter()
    interp.exec(opt)
    return interp


def test_fold_range_on_literals():
    src = """
    a = range(3)
    b = range(1, 4)
    c = range(0, 10, 2)
    """
    interp = run_opt(src)
    assert interp.env.get('a') == list(range(3))
    assert interp.env.get('b') == list(range(1, 4))
    assert interp.env.get('c') == list(range(0, 10, 2))
