"""Regression test: `except X as e:` for a native exception whose
constructor needs more than a single message argument (e.g.
json.JSONDecodeError(msg, doc, pos)) bound `e` to a bare string instead
of a real exception object, since _el_pytype_binding_value's
el_pytype(msg) reconstruction attempt fails for such types and
previously had no fallback - type(e).__name__ reported "str" instead
of the real exception type name.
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


def test_json_decode_error_type_name_preserved(monkeypatch):
    # This regression is specifically about the FFI-backed json module
    # (el/stdlib/json.py, which wraps real Python's json.JSONDecodeError).
    monkeypatch.delenv("EL_PURE_STDLIB", raising=False)
    interp = run_code("""
import json

caught_type = null
caught_msg = null
try:
    json.loads("{invalid}")
except Exception as e:
    caught_type = type(e).__name__
    caught_msg = str(e)
""")
    assert interp.env.values["caught_type"] == "JSONDecodeError"
    assert "Expecting property name" in interp.env.values["caught_msg"]
