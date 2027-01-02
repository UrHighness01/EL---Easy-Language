"""Tests for pure EL contextlib module (pure_stdlib/contextlib.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── nullcontext ───────────────────────────────────────────────────────────────

def test_nullcontext_enter(monkeypatch):
    env = run("""
import contextlib
cm = contextlib.nullcontext("hello")
with cm as val:
    result = val
""", monkeypatch)
    assert env["result"] == "hello"


def test_nullcontext_default(monkeypatch):
    env = run("""
import contextlib
cm = contextlib.nullcontext(null)
with cm as val:
    result = val
""", monkeypatch)
    assert env["result"] is None


# ── closing ───────────────────────────────────────────────────────────────────

def test_closing_calls_close(monkeypatch):
    env = run("""
import contextlib
obj = {}
obj["closed"] = false
def mock_close():
    obj["closed"] = true

obj["close"] = mock_close
with contextlib.closing(obj) as res:
    pass

closed = obj["closed"]
""", monkeypatch)
    assert env["closed"] is True


def test_closing_propagates_close_error(monkeypatch):
    # Real Python's contextlib.closing.__exit__ never catches an
    # exception raised by close() - it must propagate out of the
    # with-block, not be silently swallowed.
    import pytest
    with pytest.raises(Exception):
        run("""
import contextlib
obj = {}
def mock_close():
    raise "CloseError"

obj["close"] = mock_close
with contextlib.closing(obj) as res:
    pass
""", monkeypatch)


# ── suppress ──────────────────────────────────────────────────────────────────

def test_suppress_specific(monkeypatch):
    env = run("""
import contextlib
result = "no_error"
with contextlib.suppress("ValueError"):
    raise "ValueError"
""", monkeypatch)
    assert True  # no error means suppress worked


def test_suppress_other_error(monkeypatch):
    env = run("""
import contextlib
error = null
try:
    with contextlib.suppress("ValueError"):
        raise "TypeError"
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None  # TypeError should propagate


# ── ExitStack ─────────────────────────────────────────────────────────────────

def test_exitstack_push(monkeypatch):
    env = run("""
import contextlib
cm = contextlib.ExitStack()
closed = false
def closer():
    closed = true

cm.push(closer)
cm.close()
""", monkeypatch)
    assert True  # no error


def test_exitstack_push_cm(monkeypatch):
    env = run("""
import contextlib
cm = contextlib.ExitStack()
nc = contextlib.nullcontext(42)
val = cm.enter_context(nc)
""", monkeypatch)
    assert env["val"] == 42


def test_exitstack_enter_context(monkeypatch):
    env = run("""
import contextlib
cm = contextlib.ExitStack()
nc = contextlib.nullcontext("test_val")
val = cm.enter_context(nc)
result = cm.close()
""", monkeypatch)
    assert env["val"] == "test_val"


# ── contextmanager ──────────────────────────────────────────────────────────

def test_contextmanager_basic_enter_value(monkeypatch):
    env = run("""
import contextlib

events = []

@contextlib.contextmanager
def managed():
    events.append("enter")
    yield 42
    events.append("exit")

with managed() as val:
    r = val
""", monkeypatch)
    assert env['r'] == 42
    assert env['events'] == ["enter", "exit"]


def test_contextmanager_cleanup_runs_on_exception(monkeypatch):
    env = run("""
import contextlib

events = []

@contextlib.contextmanager
def managed():
    try:
        yield 1
    finally:
        events.append("cleanup")

caught = false
try:
    with managed() as v:
        raise ValueError("boom")
except ValueError:
    caught = true
""", monkeypatch)
    assert env['caught'] is True
    assert env['events'] == ["cleanup"]


def test_contextmanager_can_suppress_exception(monkeypatch):
    env = run("""
import contextlib

@contextlib.contextmanager
def swallow():
    try:
        yield
    except ValueError:
        pass

suppressed = true
with swallow():
    raise ValueError("boom")
    suppressed = false
""", monkeypatch)
    assert env['suppressed'] is True


# ── ExitStack ─────────────────────────────────────────────────────────────────

def test_exit_stack_usable_as_context_manager(monkeypatch):
    # Regression: _ExitStack had enter_context()/close()/push()/pop_all()
    # but no __enter__/__exit__, so `with contextlib.ExitStack() as stack:`
    # - its documented, primary usage - crashed with "Attribute
    # '__enter__' not found on instance of '_ExitStack'".
    env = run("""
import contextlib
log = []
class CM:
    def __init__(n):
        self.n = n
    def __enter__():
        log.append("enter " + str(self.n))
        return self.n
    def __exit__(exc):
        log.append("exit " + str(self.n))
        return false

with contextlib.ExitStack() as stack:
    a = stack.enter_context(CM(1))
    b = stack.enter_context(CM(2))
""", monkeypatch)
    assert env['a'] == 1
    assert env['b'] == 2
    # Exits run in LIFO order, after the with-block, like Python's ExitStack.
    assert env['log'] == ["enter 1", "enter 2", "exit 2", "exit 1"]


def test_exitstack_calls_three_param_exit_correctly(monkeypatch):
    # Regression test: ExitStack.close() always called a user class's
    # __exit__ with exactly one argument (EL's shortcut convention),
    # so a class declaring Python's usual 3-param (exc_type, exc, tb)
    # signature raised "Missing required argument" - silently swallowed
    # by the bare `except e: pass` in close(), so __exit__ never ran
    # at all and the error went unnoticed.
    env = run("""
import contextlib
log = []
class CM:
    def __enter__():
        return self
    def __exit__(exc_type, exc, tb):
        log.append((exc_type, exc, tb))
        return false

with contextlib.ExitStack() as stack:
    stack.enter_context(CM())
""", monkeypatch)
    assert env["log"] == [(None, None, None)]


def test_exitstack_callback(monkeypatch):
    # Regression test: ExitStack had no callback() method at all
    # ("Attribute 'callback' not found") - unlike push(), which expects
    # an __exit__-shaped callable, callback() registers a plain
    # zero-or-more-argument function to run at close(), in LIFO order
    # alongside push()'d callbacks.
    env = run("""
import contextlib
log = []
def record(tag):
    log.append(tag)

with contextlib.ExitStack() as stack:
    stack.callback(record, "first")
    stack.callback(record, "second")
""", monkeypatch)
    assert env["log"] == ["second", "first"]


# ── redirect_stdout ─────────────────────────────────────────────────────────

def test_redirect_stdout_captures_print_output(monkeypatch):
    # Regression test: _RedirectStdout.__enter__/__exit__ were no-op
    # stubs that never actually redirected anything, so print() inside
    # the `with` block kept writing to the real terminal and the
    # buffer stayed empty.
    env = run("""
import contextlib
import io

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    print("captured")
result = buf.getvalue()
""", monkeypatch)
    assert env["result"] == "captured\n"


def test_redirect_stdout_restores_after_exception(monkeypatch):
    env = run("""
import contextlib
import io

buf = io.StringIO()
caught = false
try:
    with contextlib.redirect_stdout(buf):
        print("inner")
        raise ValueError("boom")
except ValueError:
    caught = true
print("after")
result = buf.getvalue()
""", monkeypatch)
    assert env["caught"] is True
    assert env["result"] == "inner\n"


def test_exitstack_push_calls_context_manager_exit(monkeypatch):
    """ExitStack.push(cm) appended the context manager itself to the
    callback list and later called it as a plain function - failing
    silently (the error was swallowed), so the pushed context manager's
    __exit__ never ran. Real Python's push() registers a context
    manager's __exit__ (with the standard (exc_type, exc, tb)
    signature), or a plain callable invoked with those 3 args."""
    env = run("""
import contextlib

events = []
class CM:
    def __init__(name):
        self.name = name
    def __enter__():
        events.append("enter " + self.name)
        return self.name
    def __exit__(etype, exc, tb):
        events.append("exit " + self.name)
        return false

with contextlib.ExitStack() as stack:
    stack.push(CM("c"))
    stack.callback(lambda: events.append("cb"))

log = []
with contextlib.ExitStack() as stack:
    r = stack.push(lambda etype, exc, tb: log.append("pushed fn"))
after = events
""", monkeypatch)
    assert env["after"] == ["cb", "exit c"]
    assert env["log"] == ["pushed fn"]


def test_exit_stack_interleaves_enter_context_and_callback_in_lifo_order(monkeypatch):
    """Real Python's ExitStack unwinds enter_context()/push()/callback()
    registrations together in ONE combined LIFO order, not enter_context()
    entries first followed by all callbacks - e.g. a callback() registered
    after two enter_context() calls runs FIRST on close(), before either
    context manager's __exit__. Verified against real contextlib.ExitStack
    (CPython, both 3.13 and 3.14: order is ['cb', 2, 1])."""
    env = run("""
import contextlib

order = []

class CM:
    def __init__(n):
        self.n = n
    def __enter__():
        return self.n
    def __exit__(exc_type, exc_val, exc_tb):
        order.append(self.n)

with contextlib.ExitStack() as stack:
    stack.enter_context(CM(1))
    stack.enter_context(CM(2))
    stack.callback(lambda: order.append("cb"))
after = order
""", monkeypatch)
    assert env["after"] == ["cb", 2, 1]
