"""
Regression test: json.JSONEncoder/JSONDecoder were not exported from the
FFI json module, so referencing them raised an uncatchable internal
"attribute not found" RuntimeErrorEL instead of resolving to the real
classes (isinstance(json.JSONEncoder(), json.JSONEncoder) should be True,
matching CPython). Same bug class as the urllib.parse.ParseResult /
sqlite3.Connection missing-export fixes earlier this session.
"""
import os
import textwrap

import pytest

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


@pytest.fixture(autouse=True)
def _force_ffi_stdlib():
    old = os.environ.get("EL_PURE_STDLIB")
    os.environ["EL_PURE_STDLIB"] = "0"
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("EL_PURE_STDLIB", None)
        else:
            os.environ["EL_PURE_STDLIB"] = old


def run(src: str):
    interp = Interpreter()
    toks = Lexer(src).lex()
    program = Parser(toks).parse()
    interp.exec(program)
    return interp


def test_json_encoder_isinstance():
    interp = run(textwrap.dedent("""
    import json
    e = json.JSONEncoder()
    result = isinstance(e, json.JSONEncoder)
    """))
    assert interp.env.get("result") is True


def test_json_decoder_isinstance():
    interp = run(textwrap.dedent("""
    import json
    d = json.JSONDecoder()
    result = isinstance(d, json.JSONDecoder)
    """))
    assert interp.env.get("result") is True
