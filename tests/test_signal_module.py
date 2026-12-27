"""Regression test: signal module had no implementation at all."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_signal_constants():
    env = run("""
import signal
r1 = signal.SIGTERM
r2 = signal.SIGINT
""")
    assert env["r1"] == 15
    assert env["r2"] == 2


def test_signal_handler_invoked_on_raise_signal():
    env = run("""
import signal

received = []

def handler(signum, frame):
    received.append(signum)

old = signal.signal(signal.SIGUSR1, handler)
signal.raise_signal(signal.SIGUSR1)
signal.signal(signal.SIGUSR1, old)
r = received
""")
    assert env["r"] == [10]
