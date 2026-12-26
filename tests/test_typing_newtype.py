"""Regression test: typing.NewType() ("Symbol 'NewType' not found in
module 'typing'") wasn't implemented at all, despite real Python's
typing module exposing it as a callable identity function tagged with
__name__/__supertype__.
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


def test_newtype_is_identity_at_runtime(capsys):
    code = """
from typing import NewType

UserId = NewType("UserId", int)
uid = UserId(5)
print(uid)
print(uid + 1)
print(UserId.__name__)
print(UserId.__supertype__)
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["5", "6", "UserId", "<class 'int'>"]
