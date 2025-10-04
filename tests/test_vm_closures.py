from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _run(src: str):
    toks = Lexer(src).lex()
    block = Parser(toks).parse()
    chunk = compile_to_chunk(block)
    return VM().run(chunk)


def test_simple_closure_reads_outer():
    src = (
        "def outer(x):\n"
        "    y = x + 1\n"
        "    def inner(z):\n"
        "        return y + z\n"
        "    return inner(10)\n"
        "return outer(5)\n"
    )
    assert _run(src) == 16


def test_multi_upvalues():
    src = (
        "def make_adder(a, b):\n"
        "    def add(x):\n"
        "        return a + b + x\n"
        "    return add\n"
        "f = make_adder(2, 3)\n"
        "return f(4)\n"
    )
    assert _run(src) == 9
