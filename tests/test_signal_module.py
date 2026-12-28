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


def test_signal_handler_el_class():
    """ELClass handlers were not recognized by _adapt_handler and got
    handed to Python's signal module raw (wrong calling convention)."""
    env = run("""
import signal
calls = []
class H:
    def __init__(signum, frame):
        calls.append(signum)
old = signal.signal(signal.SIGUSR1, H)
signal.raise_signal(signal.SIGUSR1)
signal.signal(signal.SIGUSR1, old)
r = calls
""")
    assert env["r"] == [10]


def test_signal_handler_python_method():
    """PythonMethod handlers (e.g. an object method exposed via FFI) were
    dereferenced via a nonexistent `.py_func` attribute and crashed."""
    from el.ffi import PythonObject

    class Recorder:
        def __init__(self):
            self.calls = []

        def handler(self, signum, frame):
            self.calls.append(signum)

    rec = Recorder()
    interp = Interpreter()
    interp.env.values["rec"] = PythonObject(rec, "Recorder")
    interp.exec(Parser(Lexer("""
import signal
old = signal.signal(signal.SIGUSR1, rec.handler)
signal.raise_signal(signal.SIGUSR1)
signal.signal(signal.SIGUSR1, old)
""").lex()).parse())
    assert rec.calls == [10]
