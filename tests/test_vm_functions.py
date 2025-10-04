from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_run(src: str):
    toks = Lexer(src).lex()
    block = Parser(toks).parse()
    chunk = compile_to_chunk(block)
    return VM().run(chunk)


def test_simple_function_call():
    src = (
        "def add(a, b):\n"
        "    return a + b\n"
        "x = add(2, 3)\n"
        "return x\n"
    )
    assert _compile_run(src) == 5


def test_function_with_if_and_while():
    src = (
        "def f(n):\n"
        "    s = 0\n"
        "    i = 0\n"
        "    while i < n:\n"
        "        if i % 2 == 0:\n"
        "            s = s + i\n"
        "        else:\n"
        "            s = s + 0\n"
        "        i = i + 1\n"
        "    return s\n"
        "return f(5)\n"
    )
    # even numbers < 5: 0 + 2 + 4 = 6
    assert _compile_run(src) == 6
