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
    lines = [ln for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [json.loads(ln) for ln in lines]


def test_trace_json_lite_omits_heavy_fields_in_verbose(tmp_path: Path):
    src = (
        "xs = [1,2,3]\n"
        "s = 0\n"
        "for x in xs:\n"
        "  s = s + x\n"
        "return s\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "trace_lite.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_json_lite=True,
        trace_out=str(out_file),
    )
    res = vm.run(ch)
    assert isinstance(res, int)
    recs = _read_jsonl(out_file)
    assert recs and isinstance(recs[0], dict)
    # Ensure core fields exist
    r0 = recs[0]
    assert isinstance(r0.get("ip"), int)
    assert isinstance(r0.get("op"), str)
    assert isinstance(r0.get("stack_size"), int)
    assert isinstance(r0.get("ts_ns"), int)
    # Lite mode should omit heavy fields even in verbose mode
    assert "stack" not in r0
    assert "try_depth" not in r0
    assert all("locals" not in r for r in recs)
    assert all("upvalues" not in r for r in recs)


def test_trace_json_verbose_keeps_heavy_fields_when_not_lite(tmp_path: Path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    out_file = tmp_path / "trace_verbose_full.jsonl"
    vm = VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_json_lite=False,
        trace_out=str(out_file),
    )
    res = vm.run(ch)
    assert res == 3
    recs = _read_jsonl(out_file)
    # At least one record should include stack and try_depth in verbose full mode
    has_stack = any(isinstance(r.get("stack"), str) for r in recs)
    has_try_depth = any(isinstance(r.get("try_depth"), int) for r in recs)
    assert has_stack and has_try_depth
