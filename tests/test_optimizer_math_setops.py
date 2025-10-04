import math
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


def test_fold_math_and_set_ops_on_literals():
    src = """
    a = sqrt(9)
    b = sin(0)
    c = cos(0)
    u = union(set([1,2]), set([2,3]))
    i = intersection(set([1,2]), set([2,3]))
    d = difference(set([1,2]), set([2,3]))
    """
    interp = run_opt(src)
    assert interp.env.get('a') == math.sqrt(9)
    assert interp.env.get('b') == math.sin(0)
    assert interp.env.get('c') == math.cos(0)
    assert set(interp.env.get('u')) == set([1,2,3])
    assert set(interp.env.get('i')) == set([2])
    assert set(interp.env.get('d')) == set([1])
