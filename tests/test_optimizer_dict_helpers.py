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


def test_fold_keys_values_items_on_literal_dict():
    src = """
    k = keys({"a": 1, "b": 2})
    v = values({"a": 1, "b": 2})
    i = items({"a": 1, "b": 2})
    """
    interp = run_opt(src)
    assert interp.env.get('k') == ["a", "b"]
    assert interp.env.get('v') == [1, 2]
    assert interp.env.get('i') == [("a", 1), ("b", 2)]