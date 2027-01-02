"""Regression test: os.path.split()/splitext()/splitdrive() must return
a real tuple, matching real Python, not an EL list.

python_to_el()'s generic FFI conversion rule flattens an ordinary
Python tuple into an EL list (an intentional simplification elsewhere),
which silently turned os.path.split("/a/b")/splitext("a.txt")/
splitdrive("/x") - all genuine 2-tuples in real Python - into 2-element
lists: type()/isinstance(x, tuple) were wrong, and str()/print() showed
"['a', 'b']" instead of "('a', 'b')". Unpacking (`a, b = ...`) happened
to still work either way, which is why this went unnoticed.
"""
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_split_and_splitext_return_real_tuples(capsys):
    code = """
import os.path as op
print(op.split("/a/b/c"))
print(op.splitext("a.tar.gz"))
print(type(op.split("/a/b/c")))
print(isinstance(op.splitext("a.tar.gz"), tuple))
print(isinstance(op.splitext("a.tar.gz"), list))
a, b = op.split("/a/b/c")
print(a, b)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "('/a/b', 'c')",
        "('a.tar', '.gz')",
        "<class 'tuple'>",
        "True",
        "False",
        "/a/b c",
    ]
