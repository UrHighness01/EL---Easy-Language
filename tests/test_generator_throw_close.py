"""Regression tests for generator.throw()/close() interacting correctly
with try/except inside the generator body."""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    interp = Interpreter()
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_throw_caught_by_generator_except_handler():
    # Regression: generator.throw(ValueError(...)) was somehow being
    # intercepted as if it were a GeneratorExit/close signal instead of
    # reaching the generator body's own `except ValueError:` handler.
    interp = run_code("""
def echo_gen():
    received = []
    while true:
        try:
            x = yield received
            received.append(x)
        except ValueError as e:
            received.append("error:" + str(e))

g = echo_gen()
next(g)
g.send("a")
result = g.throw(ValueError("boom"))
""")
    assert interp.env.get("result") == ["a", "error:boom"]


def test_generator_exit_is_a_builtin_name_and_catchable():
    # Regression: GeneratorExit wasn't registered as a builtin
    # exception name at all, so `except GeneratorExit:` silently fell
    # back to EL's "unknown name -> catch-all variable binding" legacy
    # behavior instead of genuinely matching only close()'s signal.
    interp = run_code("""
def gen():
    try:
        yield 1
    except GeneratorExit:
        closed.append(true)
        raise

closed = []
g = gen()
next(g)
g.close()
r = closed
""")
    assert interp.env.get("r") == [True]


def test_bare_raise_inside_python_exception_handler_reraises_original():
    # Regression: a bare `raise` (no expression) inside an
    # `except SomeType as e:` handler for a *raw Python* exception
    # (reached via the except-Exception-as-py_exc dispatch path, not
    # EL's own UserExceptionEL path) always re-raised
    # UserExceptionEL(self.current_exception) instead of the actual
    # caught exception - and since self.current_exception is never set
    # along that path, this produced a bogus UserExceptionEL(None)
    # ("Error: None") instead of propagating the real exception.
    interp = run_code("""
def gen():
    try:
        yield 1
    except GeneratorExit:
        log.append("closing")
        raise

log = []
g = gen()
next(g)
g.close()

stopped = false
try:
    g.send("x")
except StopIteration:
    stopped = true
""")
    assert interp.env.get("log") == ["closing"]
    assert interp.env.get("stopped") is True
