"""Tests for print()'s sep= and end= keyword arguments.

Previously print() was a plain Python varargs function with no kwargs
support at all, so `print(1, 2, sep="-")` raised "builtin_print() got
an unexpected keyword argument 'sep'" -- any kwarg failed, not just
unusual ones.
"""
import io
import contextlib
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_capture(code: str) -> str:
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        interp.exec(tree)
    return buf.getvalue()


def test_print_default_sep_and_end():
    out = run_capture('print(1, 2, 3)\n')
    assert out == "1 2 3\n"


def test_print_custom_sep():
    out = run_capture('print(1, 2, 3, sep="-")\n')
    assert out == "1-2-3\n"


def test_print_custom_end():
    out = run_capture('print("no newline", end="")\n')
    assert out == "no newline"


def test_print_custom_sep_and_end_together():
    out = run_capture('print("a", "b", sep=", ", end="!")\n')
    assert out == "a, b!"


def test_print_no_args():
    out = run_capture('print()\n')
    assert out == "\n"


def test_print_multiple_calls_with_end_building_one_line():
    out = run_capture('print("a", end="")\nprint("b", end="")\nprint("c")\n')
    assert out == "abc\n"


def test_print_file_and_flush_kwargs():
    # Regression test: print(file=...) and flush= were accepted but
    # silently ignored (output still went to stdout).
    from el.interpreter import Interpreter
    from el.lexer import Lexer
    from el.parser import Parser
    code = """
import io
buf = io.StringIO()
print("hello", "world", file=buf, sep="-", end="!\\n")
out = buf.getvalue()
print("ok", flush=true)
"""
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    assert interp.env.get("out") == "hello-world!\n"
