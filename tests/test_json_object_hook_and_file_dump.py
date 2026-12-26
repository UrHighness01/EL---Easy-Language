"""Regression tests:
1. json.loads() didn't accept object_hook/object_pairs_hook, despite real
   Python's json.loads() supporting both.
2. json.dump()/json.load() always passed `file` straight through to
   Python's own json module, which expects a real file object with
   .write()/.read() - but io.el's pure-EL StringIO/BytesIO (what
   io.StringIO()/io.BytesIO() actually return) is an ELInstance, which
   the FFI boundary's el_to_python flattens to a plain dict of fields
   before dump()/load() even runs, losing those methods entirely
   ("'dict' object has no attribute 'write'"). Both are now tagged
   _el_raw_args to see the real ELInstance and call its methods with
   EL's own (interp, args) calling convention.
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


def test_loads_object_hook(capsys):
    code = """
import json

def hook(d):
    d["_tagged"] = true
    return d

print(json.loads('{"a": 1}', object_hook=hook))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ["{'a': 1, '_tagged': True}"]


def test_dump_and_load_with_stringio(capsys):
    code = """
import json
import io

buf = io.StringIO()
json.dump({"x": 1}, buf)
print(buf.getvalue())

buf2 = io.StringIO('{"y": 2}')
print(json.load(buf2))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == ['{"x": 1}', "{'y': 2}"]
