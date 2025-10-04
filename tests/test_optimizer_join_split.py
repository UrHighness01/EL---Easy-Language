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


def test_fold_join_and_split_with_literals():
    src = """
    a = join(",", ["a", "b", "c"])
    b = split("a b  c")
    c = split("a|b|c", "|")
    d = join("-", (1, 2, 3))
    """
    interp = run_opt(src)
    assert interp.env.get('a') == ",".join(["a","b","c"])
    assert interp.env.get('b') == "a b  c".split()
    assert interp.env.get('c') == "a|b|c".split("|")
    assert interp.env.get('d') == "-".join(["1","2","3"])  # coercion to str
