"""Regression test: threading.local() ("Attribute 'local' not found"),
threading.BoundedSemaphore() and threading.Barrier() weren't exported at
all, despite real Python's threading module exposing all three.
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


def test_threading_local_is_per_thread(capsys):
    # EL Thread targets intentionally run synchronously on the main
    # thread (the interpreter has a single shared env), so use a real
    # Python thread to observe threading.local()'s per-thread isolation.
    code = """
import threading

local = threading.local()
print(hasattr(local, "x"))
"""
    interp = run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["False"]

    import threading as _py_threading

    local = interp.env.values["local"]
    py_local = getattr(local, "py_obj", local)

    def setter():
        py_local.x = 42
        assert hasattr(py_local, "x")

    t = _py_threading.Thread(target=setter)
    t.start()
    t.join()
    assert not hasattr(py_local, "x")


def test_bounded_semaphore_and_barrier_exist(capsys):
    code = """
import threading

sem = threading.BoundedSemaphore(1)
print(sem.acquire())
sem.release()

b = threading.Barrier(1)
print(b.wait())
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "0"]
