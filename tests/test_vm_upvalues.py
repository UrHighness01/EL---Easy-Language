from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _run(src: str):
    toks = Lexer(src).lex()
    block = Parser(toks).parse()
    chunk = compile_to_chunk(block)
    return VM().run(chunk)


def test_writeable_upvalue_increment():
    src = (
        "def outer():\n"
        "    x = 0\n"
        "    def inc():\n"
        "        x = x + 1\n"
        "    inc()\n"
        "    inc()\n"
        "    return x\n"
        "return outer()\n"
    )
    assert _run(src) == 2


def test_closure_reads_updated_after_capture():
    src = (
        "def outer():\n"
        "    x = 10\n"
        "    def f():\n"
        "        return x\n"
        "    g = f\n"
        "    x = 20\n"
        "    return g()\n"
        "return outer()\n"
    )
    assert _run(src) == 20


def test_transitive_writeable_upvalue():
    src = (
        "def outer():\n"
        "    y = 1\n"
        "    def mid():\n"
        "        def inner():\n"
        "            y = y + 4\n"
        "        inner()\n"
        "    mid()\n"
        "    return y\n"
        "return outer()\n"
    )
    assert _run(src) == 5
