import json
from pathlib import Path

from el.scripts import trace_stats as ts


def test_trace_stats_total_and_range(tmp_path: Path):
    p = tmp_path / "stats.jsonl"
    p.write_text(
        '\n'.join([
            '{"ts_ns":1000000000,"op":"A"}',
            '{"ts_ns":2000000000,"op":"B"}',
            '{"ts_ns":4000000000,"op":"A"}',
        ]) + '\n',
        encoding="utf-8",
    )
    out = tmp_path / "stats_out.json"
    code = ts.main([str(p), "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    assert obj.get("total") == 3
    assert obj.get("min_ts_ns") == 1000000000
    assert obj.get("max_ts_ns") == 4000000000
    assert obj.get("duration_ns") == 3000000000
    assert obj.get("rate_per_sec")


def test_trace_stats_count_by_and_since(tmp_path: Path):
    p = tmp_path / "stats2.jsonl"
    p.write_text(
        '\n'.join([
            '{"ts_ns":1000000000,"op":"A"}',
            '{"ts_ns":3000000000,"op":"A"}',
            '{"ts_ns":5000000000,"op":"B"}',
            '{"ts_ns":6000000000,"op":"B"}',
        ]) + '\n',
        encoding="utf-8",
    )
    out = tmp_path / "stats2_out.json"
    # Since 2s from max=6s -> cutoff=4s; expect only two B's counted
    code = ts.main(["--since", "2s", "--count-by", "op", str(p), "--out", str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding="utf-8"))
    assert obj.get("total") == 2
    counts = obj.get("counts")
    assert isinstance(counts, list)
    assert any(c.get("value") == "B" and c.get("count") == 2 for c in counts)

    def test_trace_stats_format_ndjson_and_csv_counts_only(tmp_path: Path):
        base = tmp_path / 'fmt_stats.jsonl'
        base.write_text('\n'.join([
            '{"ts_ns":1,"op":"A","v":2}',
            '{"ts_ns":2,"op":"A","v":3}',
            '{"ts_ns":3,"op":"B","v":5}',
        ]) + '\n', encoding='utf-8')
        # ndjson counts only
        out_nd = tmp_path / 's_nd.jsonl'
        code = ts.main([str(base), '--count-by', 'op', '--percent', '--sum', 'v', '--format', 'ndjson', '--out', str(out_nd)])
        assert code == 0
        lines = [ln for ln in out_nd.read_text(encoding='utf-8').splitlines() if ln.strip()]
        assert len(lines) == 2
        rows = [json.loads(ln) for ln in lines]
        assert all(isinstance(r, dict) and 'value' in r and 'count' in r for r in rows)
        # csv counts only
        out_csv = tmp_path / 's.csv'
        code = ts.main([str(base), '--count-by', 'op', '--sum', 'v', '--percent', '--format', 'csv', '--out', str(out_csv)])
        assert code == 0
        csv_lines = [ln for ln in out_csv.read_text(encoding='utf-8').splitlines() if ln.strip()]
        assert csv_lines[0].startswith('value,count') and len(csv_lines) == 3
        # csv without header
        out_csv2 = tmp_path / 's2.csv'
        code = ts.main([str(base), '--count-by', 'op', '--sum', 'v', '--format', 'csv', '--no-header', '--out', str(out_csv2)])
        assert code == 0
        csv_lines2 = [ln for ln in out_csv2.read_text(encoding='utf-8').splitlines() if ln.strip()]
        assert not csv_lines2[0].startswith('value,count')

def test_trace_stats_tag_from_config(tmp_path: Path, monkeypatch):
    p = tmp_path / "stats_cfg.jsonl"
    p.write_text('{"ts_ns":1}\n', encoding="utf-8")
    (tmp_path / "el.toml").write_text('[trace_tools]\ntag = "CfgS"\n', encoding="utf-8")
    old_cwd = Path.cwd()
    try:
        monkeypatch.chdir(tmp_path)
        out = tmp_path / "stats_cfg_out.json"
        code = ts.main([str(p.name), "--out", str(out)])
        assert code == 0
        obj = json.loads(out.read_text(encoding="utf-8"))
        assert obj.get("tag") == "CfgS"
    finally:
        monkeypatch.chdir(old_cwd)


def test_trace_stats_tag_and_trace(tmp_path: Path):
    base = tmp_path / "stats_input.jsonl"
    base.write_text('{"ts_ns":10,"x":1}\n{"ts_ns":20,"x":2}\n', encoding="utf-8")
    out = tmp_path / "stats_out.json"
    code = ts.main([str(base), "--stats-tag", "T1", "--out", str(out)])
    assert code == 0
    s = json.loads(out.read_text(encoding="utf-8"))
    assert s.get("tag") == "T1"
    assert s.get("trace") == base.name
