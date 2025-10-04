from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def test_vm_vars_and_return():
    src = (
        "a = 2\n"
        "b = 3\n"
        "c = a + b\n"
        "return c\n"
    )
    chunk = _compile_src(src)
    assert VM().run(chunk) == 5


def test_vm_if_else():
    src = (
        "x = 0\n"
        "if 1:\n"
        "    x = 10\n"
        "else:\n"
        "    x = 20\n"
        "return x\n"
    )
    chunk = _compile_src(src)
    assert VM().run(chunk) == 10


def test_vm_while_loop():
    src = (
        "i = 0\n"
        "s = 0\n"
        "while i < 3:\n"
        "    s = s + i\n"
        "    i = i + 1\n"
        "return s\n"
    )
    chunk = _compile_src(src)
    assert VM().run(chunk) == 3
