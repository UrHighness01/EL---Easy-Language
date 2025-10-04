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


def test_boolean_chain_and_or_folds():
    src = """
    a = true and true and true
    b = true and false and true
    c = false or false or true
    d = false or false or false
    """
    interp = run_el(src)
    assert interp.env.get('a') is True
    assert interp.env.get('b') is False
    assert interp.env.get('c') is True
    assert interp.env.get('d') is False


def test_set_of_setliteral_is_noop():
    src = """
    s = set({1, 2, 2, 3})
    t = set(set({"a", "b", "a"}))
    """
    interp = run_el(src)
    assert set(interp.env.get('s')) == {1,2,3}
    assert set(interp.env.get('t')) == {"a","b"}
