import json
import io
import sys
from el.vm import VM
from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(txt: str):
    return [json.loads(ln) for ln in txt.splitlines() if ln.strip()]


def test_trace_tag_field_in_json(capsys):
    src = "return 42\n"
    chunk = _compile_src(src)
    vm = VM(trace=True, trace_json=True, trace_tag="session-A")
    vm.run(chunk)
    out = capsys.readouterr().out
    recs = _read_jsonl(out)
    # At least one record should carry the tag
    assert any(r.get('tag') == 'session-A' for r in recs)


def test_trace_out_dash_goes_to_stdout(monkeypatch):
    src = "return 1\n"
    chunk = _compile_src(src)
    buf = io.StringIO()
    monkeypatch.setattr(sys, 'stdout', buf)
    vm = VM(trace=True, trace_json=True, trace_out='-')
    vm.run(chunk)
    out = buf.getvalue()
    assert out.strip() != ''
    # Ensure JSON is well-formed
    _ = [json.loads(ln) for ln in out.splitlines() if ln.strip()]
