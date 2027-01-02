"""Regression test: os.splitext()/os.pipe() must return a real tuple,
matching real Python, not an EL list.

Same bug class as os.path.split()/splitext()/splitdrive() (see
test_os_path_split_splitext_return_tuple.py): python_to_el()'s generic
FFI conversion rule flattens an ordinary Python tuple into an EL list,
so os.splitext("a.txt") and os.pipe() - genuine 2-tuples in real
Python - came out as 2-element lists instead.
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


def test_os_splitext_returns_real_tuple(capsys):
    code = """
import os
r = os.splitext("a.tar.gz")
print(r)
print(type(r))
print(isinstance(r, tuple))
print(isinstance(r, list))
a, b = r
print(a, b)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "('a.tar', '.gz')",
        "<class 'tuple'>",
        "True",
        "False",
        "a.tar .gz",
    ]


def test_os_pipe_returns_real_tuple():
    code = """
import os
p = os.pipe()
is_tuple = isinstance(p, tuple)
is_list = isinstance(p, list)
r, w = p
"""
    interp = run_code(code)
    import os as _os
    r, w = interp.env.get("r"), interp.env.get("w")
    try:
        assert interp.env.get("is_tuple") is True
        assert interp.env.get("is_list") is False
    finally:
        _os.close(r)
        _os.close(w)
