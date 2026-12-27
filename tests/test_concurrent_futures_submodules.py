"""Regression test: concurrent.futures.thread and concurrent.futures.process
were unreachable dotted submodules even though concurrent.futures itself
worked (same flat-module-blocks-submodule pattern as http.cookies etc.)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_futures_thread_submodule():
    env = run("""
import concurrent.futures.thread
r = concurrent.futures.thread.ThreadPoolExecutor
""")
    assert env["r"] is not None


def test_futures_process_submodule():
    env = run("""
import concurrent.futures.process
r = concurrent.futures.process.ProcessPoolExecutor
""")
    assert env["r"] is not None
