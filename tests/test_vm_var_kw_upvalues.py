from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _run(src: str):
    toks = Lexer(src).lex()
    block = Parser(toks).parse()
    chunk = compile_to_chunk(block)
    return VM().run(chunk)


def test_closure_with_vararg_upvalues():
    src = (
        "def outer(a, *rest):\n"
        "    b = 3\n"
        "    def inner(x):\n"
        "        return a + b + x\n"
        "    return inner(4)\n"
        "return outer(2, 9, 8)\n"
    )
    assert _run(src) == 9


def test_closure_with_kwvar_upvalues():
    src = (
        "def outer(a, **kw):\n"
        "    b = 5\n"
        "    def inner(x):\n"
        "        return a + b + x\n"
        "    return inner(4)\n"
        "return outer(2, z=11)\n"
    )
    assert _run(src) == 11
