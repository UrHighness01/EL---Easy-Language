"""Regression test: pickle.dump()/pickle.load() passed an EL-native
file-like object (io.BytesIO() - what io.el's pure-EL _BytesIO class
returns, an ELInstance) straight through to real Python's pickle, which
calls .write()/.read()/.readline() on it directly - a plain Python call
that fails ("Function.__call__() missing 1 required positional
argument: 'args'") since those are bound EL methods expecting EL's own
(interp, args) calling convention, not a plain Python call.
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


def test_pickle_dump_and_load_roundtrip_through_bytesio(capsys):
    code = """
import pickle
import io

buf = io.BytesIO()
pickle.dump({"a": 1}, buf)
print(len(buf.getvalue()) > 0)

buf.seek(0)
print(pickle.load(buf))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["True", "{'a': 1}"]
