import json
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(p: Path):
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_trace_json_filter_lower_and_upper(tmp_path):
    src = (
        "def Foo():\n"
        "  return 1\n"
        "x = Foo()\n"
        "return x\n"
    )
    ch = _compile_src(src)
    out = tmp_path / "t.jsonl"
    # Only allow function named 'foo' via lower(fn)
    vm = VM(trace=True, trace_json=True, trace_out=str(out), trace_json_filter='lower(fn)==foo')
    vm.run(ch)
    recs = _read_jsonl(out)
    assert recs
    # If records exist, ensure any rec with fn present passes lower()==foo
    for r in recs:
        if 'fn' in r and r['fn'] is not None:
            assert str(r['fn']).lower() == 'foo'


def test_trace_json_filter_coalesce(tmp_path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    out = tmp_path / "t2.jsonl"
    # coalesce on a non-existent field ensures comparison uses default value
    vm = VM(trace=True, trace_json=True, trace_out=str(out), trace_json_filter='coalesce(nonexistent,42)==42')
    vm.run(ch)
    recs = _read_jsonl(out)
    assert len(recs) > 0
