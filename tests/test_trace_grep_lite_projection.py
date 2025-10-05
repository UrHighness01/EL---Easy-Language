import json
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM
from el.scripts import trace_grep as tg


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(p: Path):
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_trace_grep_projection_handles_missing_heavy_fields_in_lite(tmp_path: Path):
    # Produce a verbose JSON trace in lite mode
    src = (
        "xs = [1,2,3,4]\n"
        "s = 0\n"
        "for x in xs:\n"
        "  s = s + x\n"
        "return s\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "lite_trace.jsonl"
    VM(
        trace=True,
        trace_verbose=True,
        trace_json=True,
        trace_json_lite=True,
        trace_locals=True,
        trace_upvalues=True,
        trace_out=str(base),
    ).run(ch)

    # Project heavy fields via trace_grep; they should appear as null (missing in source records)
    out = tmp_path / "proj.jsonl"
    code = tg.main([
        "--fields",
        "ip,op,stack,locals,upvalues,try_depth",
        str(base),
        "--out",
        str(out),
    ])
    assert code == 0
    recs = _read_jsonl(out)
    assert recs and isinstance(recs[0], dict)
    # All projected heavy fields should be null in lite mode
    assert all(r.get("stack") is None for r in recs)
    assert all(r.get("locals") is None for r in recs)
    assert all(r.get("upvalues") is None for r in recs)
    assert all(r.get("try_depth") is None for r in recs)

