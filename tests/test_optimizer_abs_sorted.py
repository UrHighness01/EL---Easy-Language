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


def test_fold_abs_and_sorted_on_literals():
    src = """
    a = abs(-5)
    b = abs(3.5)
    c = sorted([3,1,2])
    d = sorted(("b","a","c"), reverse=false)
    """
    interp = run_opt(src)
    assert interp.env.get('a') == abs(-5)
    assert interp.env.get('b') == abs(3.5)
    assert interp.env.get('c') == sorted([3,1,2])
    assert interp.env.get('d') == sorted(["b","a","c"], reverse=False)
