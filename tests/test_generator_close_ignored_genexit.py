"""Generator.close() when the generator ignores GeneratorExit.

If a generator's GeneratorExit handler yields another value instead of
exiting, CPython's close() raises RuntimeError('generator ignored
GeneratorExit') and marks the generator closed (a later next() raises
StopIteration). Previously EL's close() returned normally.

Also checks the normal paths: catching GeneratorExit and returning,
raising a different exception, and finally-block cleanup.
"""
from __future__ import annotations

from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code):
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_close_ignored_genexit_raises_runtime_error():
    env = run("""
def g():
    try:
        yield 1
    except GeneratorExit:
        yield 2
gg = g()
next(gg)
r = "none"
try:
    gg.close()
except RuntimeError as e:
    r = str(e)
""")
    assert env["r"] == "generator ignored GeneratorExit"


def test_generator_closed_after_ignored_genexit():
    env = run("""
def g():
    try:
        yield 1
    except GeneratorExit:
        yield 2
gg = g()
next(gg)
try:
    gg.close()
except RuntimeError:
    pass
try:
    next(gg)
    r = "value"
except StopIteration:
    r = "StopIteration"
""")
    assert env["r"] == "StopIteration"


def test_close_catching_genexit_is_clean():
    env = run("""
def g():
    try:
        yield 1
    except GeneratorExit:
        pass
gg = g()
next(gg)
r = gg.close()
""")
    assert env["r"] is None


def test_close_handler_raising_other_exception_propagates():
    env = run("""
def g():
    try:
        yield 1
    except GeneratorExit:
        raise ValueError("inside")
gg = g()
next(gg)
try:
    gg.close()
except ValueError as e:
    r = str(e)
""")
    assert env["r"] == "inside"


def test_close_runs_finally():
    env = run("""
events = []
def g():
    try:
        yield 1
    finally:
        events.append("fin")
gg = g()
next(gg)
gg.close()
r = events
""")
    assert env["r"] == ["fin"]
