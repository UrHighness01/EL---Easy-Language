"""Regression test: hashlib.sha256() (and friends) required a `data`
argument, so the common incremental-hashing use case - create with no
data, call .update() per chunk, then .hexdigest() - wasn't reachable at
all ("sha256() missing 1 required positional argument: 'data'"). Calling
with data still returns the hexdigest string directly, unchanged, for
backward compatibility with existing callers.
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


def test_incremental_update_matches_one_shot(capsys):
    code = """
import hashlib

h = hashlib.sha256()
h.update(b"hello ")
h.update(b"world")
print(h.hexdigest())
print(h.hexdigest() == hashlib.sha256("hello world"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "b94d27b9934d3e08a52e52d7da7dabfac484efe37a5380ee9088f7ace2efcde9",
        "True",
    ]
