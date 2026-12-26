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


def test_loads_object_pairs_hook_pure_overlay(capsys, monkeypatch):
    """The pure json overlay's loads() only accepted object_hook, so
    json.loads(..., object_pairs_hook=...) raised "Unexpected keyword
    args: object_pairs_hook" - Python's object_pairs_hook takes the list
    of decoded (key, value) pairs per object and takes priority over
    object_hook."""
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    code = """
import json

def hook(pairs):
    d = {}
    for p in pairs:
        d[p[0]] = p[1]
    d["_n"] = len(pairs)
    return d

print(json.loads('{"x": 1, "y": {"z": 2}}', object_pairs_hook=hook))
print(json.loads('{"a": 1}', object_hook=lambda d: {"hooked": d["a"]}, object_pairs_hook=lambda p: "pairs"))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "{'x': 1, 'y': {'z': 2, '_n': 1}, '_n': 2}",
        "pairs",
    ]


def test_loads_parse_float_parse_int_parse_constant_ffi(monkeypatch, capsys):
    """The FFI json.loads() wrapper only forwarded object_hook/
    object_pairs_hook, so the standard parse_float/parse_int/
    parse_constant hooks raised "loads() got an unexpected keyword
    argument"."""
    monkeypatch.setenv("EL_PURE_STDLIB", "0")
    code = """
import json

d = json.loads('{"a": 1.5, "b": 2}', parse_float=lambda s: "F:" + s, parse_int=lambda s: "I:" + s)
print(d["a"], d["b"])
print(json.loads('[NaN, Infinity]', parse_constant=lambda s: "C:" + s))
"""
    run_code(code)
    out = capsys.readouterr().out.splitlines()
    assert out == [
        "F:1.5 I:2",
        "['C:NaN', 'C:Infinity']",
    ]
