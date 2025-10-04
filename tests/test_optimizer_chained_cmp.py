from el.optimizer import optimize_block
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter
import textwrap


def run_el(src: str):
    src = textwrap.dedent(src).lstrip("\n")
    tokens = Lexer(src).lex()
    program = Parser(tokens).parse()
    optimized = optimize_block(program)
    interp = Interpreter()
    interp.exec(optimized)
    return interp


def test_chained_comparisons_fold_true():
    src = """
    a = 1 < 2 < 3
    b = 3 >= 2 >= 2
    c = -1 < 0 < 10
    """
    interp = run_el(src)
    assert interp.env.get('a') is True
    assert interp.env.get('b') is True
    assert interp.env.get('c') is True


def test_chained_comparisons_fold_false():
    src = """
    a = 1 < 2 < 2
    b = 3 > 4 > 1
    c = 5 <= 4 <= 3
    """
    interp = run_el(src)
    assert interp.env.get('a') is False
    assert interp.env.get('b') is False
    assert interp.env.get('c') is False


def test_non_literal_chain_does_not_fold():
    src = """
    x = 2
    a = 1 < x < 3
    """
    interp = run_el(src)
    # Evaluated at runtime, but still must be correct
    assert interp.env.get('a') is True
