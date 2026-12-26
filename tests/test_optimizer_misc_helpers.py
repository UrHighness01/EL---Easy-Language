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


def test_fold_enumerate_zip_type_on_literals():
    src = """
    e = enumerate(["a","b","c"])  # -> [(0,"a"),(1,"b"),(2,"c")]
    z = zip([1,2,3], ["x","y"])  # -> [(1,"x"),(2,"y")]
    t1 = type(123)
    t2 = type([1,2])
    t3 = type({"a":1})
    """
    interp = run_opt(src)
    assert list(interp.env.get('e')) == list(enumerate(["a","b","c"]))
    assert list(interp.env.get('z')) == list(zip([1,2,3], ["x","y"]))
    assert interp.env.get('t1') == 'int'
    assert interp.env.get('t2') == 'list'
    assert interp.env.get('t3') == 'dict'
