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


def test_fold_casts_and_set_on_literals():
    src = """
    a = int("3")
    b = float("2.5")
    c = str(42)
    d = set([1,2,2,3])
    e = set()
    """
    interp = run_opt(src)
    assert interp.env.get('a') == int("3")
    assert interp.env.get('b') == float("2.5")
    assert interp.env.get('c') == str(42)
    # The set literal order isn't guaranteed; interpreter builds a set() object from literals
    assert set(interp.env.get('d')) == set([1,2,3])
    assert set(interp.env.get('e')) == set()
