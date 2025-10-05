import json
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM
from el.scripts import trace_grep as tg
import io
import sys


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


def test_trace_grep_count_by_multi_fields(tmp_path: Path):
    # Create a small JSONL with pairs of fields
    p = tmp_path / "agg_multi.jsonl"
    p.write_text(
        '\n'.join([
            '{"a":"X","b":1}',
            '{"a":"X","b":1}',
            '{"a":"Y","b":2}',
            '{"a":"X","b":2}',
        ]) + '\n',
        encoding="utf-8",
    )
    out = tmp_path / "agg_multi_out.json"
    code = tg.main([str(p), "--count-by", "a,b", "--out", str(out)])
    assert code == 0
    arr = json.loads(out.read_text(encoding="utf-8"))
    # Expect results like {"value": ["X", 1], "count": 2}, ...
    assert any(x.get("value") == ["X", 1] and x.get("count") == 2 for x in arr)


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


def test_trace_grep_stdin_basic(tmp_path: Path):
    # Verify that '-' reads from stdin and respects predicate and projection
    data = '\n'.join([
        '{"op":"A","x":1}',
        '{"op":"B","x":2}',
        'not json',
        '{"op":"A","x":3}'
    ]) + '\n'
    old_stdin = sys.stdin
    try:
        sys.stdin = io.StringIO(data)
        out = tmp_path / "stdin_out.jsonl"
        code = tg.main(["--predicate", "op=='A'", "-", "--fields", "op,x", "--out", str(out)])
        assert code == 0
        lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
        assert len(lines) == 2
        objs = [json.loads(ln) for ln in lines]
        assert all(o.get("op") == "A" for o in objs)
        # Projection kept only requested fields
        assert all(set(o.keys()) <= {"op", "x"} for o in objs)
    finally:
        sys.stdin = old_stdin


def test_trace_grep_sum_total_and_grouped(tmp_path: Path):
    p = tmp_path / "sum.jsonl"
    p.write_text(
        '\n'.join([
            '{"op":"A","v":1}',
            '{"op":"A","v":2}',
            '{"op":"B","v":10}',
            '{"op":"B","v":-3}',
            'not json',
        ]) + '\n',
        encoding="utf-8",
    )
    # Total sum
    out1 = tmp_path / "sum_total.json"
    code = tg.main(["--sum", "v", str(p), "--out", str(out1)])
    assert code == 0
    obj = json.loads(out1.read_text(encoding="utf-8"))
    # 1 + 2 + 10 - 3 = 10
    assert obj.get("sum") == 10
    # Grouped sum by op
    out2 = tmp_path / "sum_group.json"
    code = tg.main(["--count-by", "op", "--sum", "v", str(p), "--out", str(out2)])
    assert code == 0
    arr = json.loads(out2.read_text(encoding="utf-8"))
    assert any(x.get("value") == "A" and x.get("sum") == 3 for x in arr)
    assert any(x.get("value") == "B" and x.get("sum") == 7 for x in arr)


def test_trace_grep_stats_tag_counts(tmp_path: Path):
    p = tmp_path / "agg_tag.jsonl"
    p.write_text('\n'.join([
        '{"a":"X"}', '{"a":"X"}', '{"a":"Y"}'
    ]) + '\n', encoding="utf-8")
    out = tmp_path / "agg_tag_out.json"
    code = tg.main([str(p), "--count-by", "a", "--stats-tag", "Run1", "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    assert obj.get("tag") == "Run1"
    assert obj.get("trace") == p.name
    assert isinstance(obj.get("counts"), list)


def test_trace_grep_stats_tag_sum(tmp_path: Path):
    p = tmp_path / "sum_tag.jsonl"
    p.write_text('\n'.join([
        '{"v":1}', '{"v":2}', '{"v":3}'
    ]) + '\n', encoding="utf-8")
    out = tmp_path / "sum_tag_out.json"
    code = tg.main(["--sum", "v", str(p), "--stats-tag", "S1", "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    assert obj.get("sum") == 6
    assert obj.get("tag") == "S1"
    assert obj.get("trace") == p.name


def test_trace_grep_stats_tag_from_config(tmp_path: Path, monkeypatch):
    p = tmp_path / "sum_cfg.jsonl"
    p.write_text('{"v":1}\n{"v":2}\n', encoding="utf-8")
    (tmp_path / "el.toml").write_text('[trace_tools]\ntag = "CfgTag"\n', encoding="utf-8")
    # Run from tmp dir to pick up el.toml
    old_cwd = Path.cwd()
    try:
        monkeypatch.chdir(tmp_path)
        out = tmp_path / "sum_cfg_out.json"
        code = tg.main(["--sum", "v", str(p.name), "--out", str(out)])
        assert code == 0
        obj = json.loads(out.read_text(encoding="utf-8"))
        assert obj.get("sum") == 3
        assert obj.get("tag") == "CfgTag"
    finally:
        monkeypatch.chdir(old_cwd)


def test_trace_grep_counts_with_metadata_totals_and_provenance(tmp_path: Path):
    p = tmp_path / "m.jsonl"
    p.write_text('\n'.join([
        '{"ts_ns":1,"g":"X","v":2}',
        '{"ts_ns":2,"g":"Y","v":3}',
        '{"ts_ns":3,"g":"X","v":5}'
    ]) + '\n', encoding="utf-8")
    out = tmp_path / "m_out.jsonl"
    # Use --stats-tag to trigger wrapper
    code = tg.main(["--count-by", "g", "--sum", "v", "--stats-tag", "S1", str(p), "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8").splitlines()[0])
    assert isinstance(obj, dict) and isinstance(obj.get("counts"), list)
    # Provenance
    gb = obj.get("generated_by")
    assert isinstance(gb, dict) and gb.get("tool") == "trace_grep" and isinstance(gb.get("version"), str)
    # Totals
    assert obj.get("total_count") == 3
    assert abs(float(obj.get("total_sum", 0.0)) - 10.0) < 1e-6
    # Tag/trace present
    assert obj.get("tag") == "S1"
    assert obj.get("trace") == p.name

def test_trace_grep_wrap_without_tag_includes_wrapper_and_provenance(tmp_path: Path):
    p = tmp_path / "w.jsonl"
    p.write_text('\n'.join([
        '{"ts_ns":1,"g":"A","v":1}',
        '{"ts_ns":2,"g":"A","v":2}',
        '{"ts_ns":3,"g":"B","v":3}'
    ]) + '\n', encoding="utf-8")
    out = tmp_path / "w_out.jsonl"
    # Use --wrap to force wrapper without providing --stats-tag
    code = tg.main(["--count-by", "g", "--sum", "v", "--wrap", str(p), "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8").splitlines()[0])
    assert isinstance(obj, dict) and isinstance(obj.get("counts"), list)
    # Provenance present
    gb = obj.get("generated_by")
    assert isinstance(gb, dict) and gb.get("tool") == "trace_grep" and isinstance(gb.get("version"), str)
    # Totals present
    assert obj.get("total_count") == 3
    assert abs(float(obj.get("total_sum", 0.0)) - 6.0) < 1e-6
    # Trace filename present because a single file was given
    assert obj.get("trace") == p.name

def test_trace_grep_format_ndjson_and_csv(tmp_path: Path):
    p = tmp_path / 'fmt.jsonl'
    p.write_text('\n'.join([
        '{"ts_ns":1,"g":"A","v":2}',
        '{"ts_ns":2,"g":"A","v":3}',
        '{"ts_ns":3,"g":"B","v":5}',
    ]) + '\n', encoding='utf-8')
    # ndjson output: one JSON object per line
    out_nd = tmp_path / 'out_nd.jsonl'
    code = tg.main(['--count-by', 'g', '--sum', 'v', '--percent', '--format', 'ndjson', str(p), '--out', str(out_nd)])
    assert code == 0
    lines = [ln for ln in out_nd.read_text(encoding='utf-8').splitlines() if ln.strip()]
    assert len(lines) == 2
    rows = [json.loads(ln) for ln in lines]
    assert all(isinstance(r, dict) and 'value' in r and 'count' in r for r in rows)
    # csv output: header + rows; multi-field values are serialized as JSON strings
    out_csv = tmp_path / 'out.csv'
    code = tg.main(['--count-by', 'g', '--sum', 'v', '--percent', '--format', 'csv', str(p), '--out', str(out_csv)])
    assert code == 0
    data = [ln for ln in out_csv.read_text(encoding='utf-8').splitlines() if ln.strip()]
    # header + 2 rows
    assert data[0].startswith('value,count') and len(data) == 3
    # csv with wrapper requested should force json
    out_forced = tmp_path / 'forced.jsonl'
    code = tg.main(['--count-by', 'g', '--format', 'csv', '--wrap', str(p), '--out', str(out_forced)])
    assert code == 0
    obj = json.loads(out_forced.read_text(encoding='utf-8').splitlines()[0])
    assert isinstance(obj, dict) and 'counts' in obj
    # csv no header
    out_csv2 = tmp_path / 'out_noh.csv'
    code = tg.main(['--count-by', 'g', '--format', 'csv', '--no-header', str(p), '--out', str(out_csv2)])
    assert code == 0
    data2 = [ln for ln in out_csv2.read_text(encoding='utf-8').splitlines() if ln.strip()]
    assert not data2[0].startswith('value,count')
