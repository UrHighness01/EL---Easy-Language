"""Regression test: closing a generator whose body has a `with` block
around a live `yield` passed the internal `_GeneratorCloseSignal` class
itself as __exit__'s exc_type, instead of GeneratorExit (what real
Python passes). _GeneratorCloseSignal exists only to survive EL's
generic `except Exception` dispatch wrapper (it deliberately can't
subclass the real GeneratorExit, a BaseException) and is tagged with
el_pytype = GeneratorExit for exactly this purpose, but _exc_type_of
wasn't consulting that tag.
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


def test_with_exit_sees_generator_exit_type_on_close(capsys):
    code = """
class CM:
    def __enter__():
        return self
    def __exit__(exc_type, exc_val, exc_tb):
        print(exc_type.__name__)
        return false

def gen():
    with CM():
        yield 1
        yield 2

g = gen()
print(next(g))
g.close()
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["1", "GeneratorExit"]
