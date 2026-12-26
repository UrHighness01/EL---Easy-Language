"""Regression test: concurrent.futures ("Module 'concurrent.futures'
not found") wasn't implemented at all, despite being a commonly-used
module for thread/process pool-based concurrency. Implemented as a
thin FFI wrapper (el/stdlib/concurrent/futures.py) around Python's real
concurrent.futures, mirroring threading.py's own pattern for calling an
EL-native callable passed to submit()/map() with EL's (interp, args)
convention.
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


def test_threadpoolexecutor_map_and_submit(capsys):
    code = """
import concurrent.futures as cf

def square(x):
    return x * x

with cf.ThreadPoolExecutor(max_workers=4) as ex:
    results = list(ex.map(square, [1, 2, 3, 4]))
    print(results)
    future = ex.submit(square, 5)
    print(future.result())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["[1, 4, 9, 16]", "25"]


def test_as_completed_and_wait(capsys):
    code = """
import concurrent.futures as cf

def square(x):
    return x * x

with cf.ThreadPoolExecutor(max_workers=2) as ex:
    futures = [ex.submit(square, i) for i in range(3)]
    results = sorted(f.result() for f in cf.as_completed(futures))
    print(results)
    done, not_done = cf.wait(futures)
    print(len(done), len(not_done))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["[0, 1, 4]", "3 0"]
