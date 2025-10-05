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


def test_trace_grep_filters_by_op(tmp_path: Path):
    src = (
        "x = 0\n"
        "i = 0\n"
        "while i < 5:\n"
        "  x = x + i\n"
        "  i = i + 1\n"
        "return x\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "grep.jsonl"
    VM(trace=True, trace_json=True, trace_out=str(base)).run(ch)
    out = tmp_path / "filtered.jsonl"
    code = tg.main(["--predicate", "op==ADD", str(base), "--out", str(out)])
    assert code == 0
    recs = _read_jsonl(out)
    assert recs and all(r.get("op") == "ADD" for r in recs)


def test_trace_grep_projects_fields(tmp_path: Path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "return c\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "grep2.jsonl"
    VM(trace=True, trace_json=True, trace_out=str(base)).run(ch)
    out = tmp_path / "proj.jsonl"
    code = tg.main(["--predicate", "has(op)", str(base), "--fields", "op,ip", "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines
    obj = json.loads(lines[0])
    assert set(obj.keys()) <= {"op", "ip"}


def test_trace_grep_count_by(tmp_path: Path):
    src = (
        "a = 1\n"
        "b = 2\n"
        "c = a + b\n"
        "d = a + b\n"
        "return c + d\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "grep3.jsonl"
    VM(trace=True, trace_json=True, trace_out=str(base)).run(ch)
    out = tmp_path / "agg.json"
    code = tg.main(["--predicate", "has(op)", str(base), "--count-by", "op", "--out", str(out)])
    assert code == 0
    arr = json.loads(out.read_text(encoding="utf-8"))
    assert isinstance(arr, list) and all("value" in x and "count" in x for x in arr)


def test_trace_grep_min_ts_ns(tmp_path: Path):
    p = tmp_path / "ts.jsonl"
    p.write_text('{"ts_ns":1,"op":"A"}\n{"ts_ns":5,"op":"B"}\n', encoding="utf-8")
    out = tmp_path / "ts_out.jsonl"
    code = tg.main(["--min-ts-ns", "2", str(p), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 1 and json.loads(lines[0])["op"] == "B"


def test_trace_grep_since_duration(tmp_path: Path):
    # ts_ns values are in nanoseconds; use seconds-scale to match --since parsing
    p = tmp_path / "since.jsonl"
    p.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":5000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    out = tmp_path / "since_out.jsonl"
    code = tg.main(["--since", "2s", str(p), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    # Max ts=5s -> cutoff is 3s; only B should remain
    assert len(lines) == 1 and json.loads(lines[0])["op"] == "B"
