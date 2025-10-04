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


def test_fold_bool_and_reversed_on_literals():
    src = """
    a = bool(0)
    b = bool("")
    c = bool([1,2])
    d = bool({})
    e = reversed([1,2,3])
    f = reversed(("a","b"))
    """
    interp = run_opt(src)
    assert interp.env.get('a') == False
    assert interp.env.get('b') == False
    assert interp.env.get('c') == True
    assert interp.env.get('d') == False
    assert interp.env.get('e') == [3,2,1]
    assert interp.env.get('f') == ["b","a"]
