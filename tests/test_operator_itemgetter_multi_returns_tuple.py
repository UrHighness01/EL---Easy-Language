"""Regression test: operator.itemgetter() with multiple items must
return a real tuple (matching CPython), not an EL list.

el/stdlib/operator.py's default (FFI-backed) itemgetter() used to
delegate straight to Python's own operator.itemgetter and let the
call return through the generic FFI call boundary, which flattens any
plain tuple into an EL list - so itemgetter(1, 3)([10, 20, 30, 40])
printed as "[20, 40]" (type "list") instead of CPython's "(20, 40)"
(type "tuple"). attrgetter/methodcaller already avoided this by being
hand-rolled EL-native wrapper classes tagged _el_raw_args, which skip
that generic conversion.
"""
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch, pure_stdlib=False):
    if pure_stdlib:
        monkeypatch.setenv("EL_PURE_STDLIB", "1")
    else:
        monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


CODE = """
import operator
f = operator.itemgetter(1, 3)
result = f([10, 20, 30, 40])
result_type = type(result)
single = operator.itemgetter(1)([10, 20, 30])
"""


def test_itemgetter_multiple_items_returns_tuple_default(monkeypatch):
    env = run(CODE, monkeypatch, pure_stdlib=False)
    assert env["result"] == (20, 40)
    assert env["result_type"] == "tuple"
    assert env["single"] == 20


def test_itemgetter_multiple_items_returns_tuple_pure_stdlib(monkeypatch):
    env = run(CODE, monkeypatch, pure_stdlib=True)
    assert env["result"] == (20, 40)
    assert env["result_type"] == "tuple"
    assert env["single"] == 20
