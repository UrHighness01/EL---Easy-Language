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


def test_fold_dict_get_with_hit_and_miss():
    src = """
    a = get({"x": 1, "y": 2}, "x")
    b = get({"x": 1, "y": 2}, "z", 99)
    c = get({"x": 1, "y": 2}, "z")
    """
    interp = run_opt(src)
    assert interp.env.get('a') == 1
    assert interp.env.get('b') == 99
    # No default provided; should be None according to builtins.get behavior
    assert interp.env.get('c') is None
