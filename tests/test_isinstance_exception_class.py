"""Regression test: isinstance(obj, SomeBuiltinExceptionPlaceholder) raised
"isinstance() arg 2 must be a class or tuple of classes" for EL's
ExceptionClass placeholders (ValueError, RuntimeError, BaseException, ...)
even when checking against a real raised exception, since
_el_isinstance_check only handled ELClass/real-Python-type second
arguments. This also broke contextlib.suppress(ValueError) for a real
ValueError, and more generally any pure-EL code trying to check a caught
exception's type by name via isinstance() instead of except-matching.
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


def test_isinstance_matches_real_python_exception_by_name():
    interp = run_code("""
r = null
try:
    1 / 0
except Exception as e:
    r = isinstance(e, ZeroDivisionError)
""")
    assert interp.env.get("r") is True


def test_isinstance_rejects_mismatched_exception_class():
    interp = run_code("""
r = null
try:
    1 / 0
except Exception as e:
    r = isinstance(e, ValueError)
""")
    assert interp.env.get("r") is False


def test_isinstance_matches_el_dict_style_exception_object_directly():
    # The dict-style EL exception value itself (before TryExcept unwraps
    # it to its bare message for the `as e` binding) should match by name.
    interp = run_code("""
exc = ValueError("boom")
r = isinstance(exc, ValueError)
""")
    assert interp.env.get("r") is True


def test_type_of_dict_style_exception_instance_returns_exception_class():
    """type() on a directly-constructed builtin exception instance
    (ExceptionClass.__call__'s {'__type__': ..., 'value': ...} dict,
    e.g. `ValueError("x")` without raising it) previously fell through
    to the generic type(x).__name__ fallback, returning the bare
    string "dict" instead of the ExceptionClass itself.
    """
    interp = run_code("""
e = ValueError("x")
t = type(e)
r = repr(t)
""")
    assert interp.env.get("r") == "<class 'ValueError'>"


def test_str_of_unconstructed_builtin_exception_gives_message_not_dict_repr():
    """str(ValueError("a")) on a directly-constructed (not raised/
    caught) builtin exception instance previously leaked the raw
    {'__type__': ..., 'value': 'a'} dict repr instead of just "a",
    both via the top-level str() builtin and via print().
    """
    interp = run_code("""
e = ValueError("a")
s = str(e)
e2 = TypeError()
s2 = str(e2)
""")
    assert interp.env.get("s") == "a"
    assert interp.env.get("s2") == ""


def test_print_of_unconstructed_builtin_exception_gives_message_not_dict_repr(capsys):
    run_code("""
e = ValueError("v")
print(e)
""")
    assert capsys.readouterr().out.strip() == "v"


def test_isinstance_matches_dict_subscript_keyerror_bound_to_raw_type():
    """KeyError (unlike ValueError/RuntimeError/...) is bound directly
    to the real Python KeyError type rather than wrapped in an
    ExceptionClass - so the dict-style el_pytype tagging done for a
    RuntimeErrorEL raised by a dict subscript miss (`{}["missing"]`)
    previously only mattered for the ExceptionClass isinstance branch,
    not the generic `isinstance(cls, type)` branch KeyError actually
    goes through, so `isinstance(e, KeyError)` on it returned False -
    breaking contextlib.suppress(KeyError) for a real subscript miss.
    """
    interp = run_code("""
r = null
try:
    {}["missing"]
except Exception as e:
    r = isinstance(e, KeyError)
""")
    assert interp.env.get("r") is True


def test_contextlib_suppress_catches_dict_subscript_keyerror(monkeypatch):
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = run_code("""
import contextlib
reached = false
with contextlib.suppress(KeyError):
    {}["missing"]
    reached = true
after = false
with contextlib.suppress(KeyError):
    pass
after = true
""")
    assert interp.env.get("reached") is False
    assert interp.env.get("after") is True
