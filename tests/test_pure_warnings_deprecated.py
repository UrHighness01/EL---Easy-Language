"""Regression test: warnings.el lacked the deprecated() decorator
(Python 3.13's warnings.deprecated) for both functions and classes."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_deprecated_function(monkeypatch):
    env = run("""
import warnings

@warnings.deprecated("use new_func instead")
def old_func():
    return 42

with warnings.catch_warnings(record=true) as w:
    warnings.simplefilter("always")
    r = old_func()
    count = len(w)
    msg = w[0].message
""", monkeypatch)
    assert env["r"] == 42
    assert env["count"] == 1
    assert env["msg"] == "use new_func instead"


def test_deprecated_class(monkeypatch):
    env = run("""
import warnings

class Base:
    def __init__():
        pass

@warnings.deprecated("use NewClass instead")
class OldClass(Base):
    pass

with warnings.catch_warnings(record=true) as w:
    warnings.simplefilter("always")
    o = OldClass()
    count = len(w)
""", monkeypatch)
    assert env["count"] == 1


def test_catch_warnings_nested_recording_restored(monkeypatch):
    # Exiting an inner catch_warnings(record=True) used to clear the
    # module-level recording state unconditionally, so an enclosing
    # record=True block stopped collecting warnings afterwards.
    env = run("""
import warnings

with warnings.catch_warnings(record=true) as outer:
    warnings.simplefilter("always")
    warnings.warn("first")
    with warnings.catch_warnings(record=true) as inner:
        warnings.warn("second")
    warnings.warn("third")
    with warnings.catch_warnings(record=false):
        warnings.warn("fourth")
    warnings.warn("fifth")
    oc = len(outer)
    ic = len(inner)
""", monkeypatch)
    assert env["oc"] == 4
    assert env["ic"] == 1
