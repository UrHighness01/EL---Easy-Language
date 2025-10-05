import json
import time
from pathlib import Path

from el.lexer import Lexer
from el.parser import Parser
from el.compiler import compile_to_chunk
from el.vm import VM
from el.scripts import trace_tail as tt


def _compile_src(src: str):
    tokens = Lexer(src).lex()
    block = Parser(tokens).parse()
    return compile_to_chunk(block)


def _read_jsonl(p: Path):
    return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_trace_tail_batch_reads_current_file(tmp_path: Path):
    src = (
        "x = 0\n"
        "i = 0\n"
        "while i < 3:\n"
        "  x = x + i\n"
        "  i = i + 1\n"
        "return x\n"
    )
    ch = _compile_src(src)
    base = tmp_path / "tail.jsonl"
    VM(trace=True, trace_json=True, trace_out=str(base)).run(ch)
    out = tmp_path / "tail_out.jsonl"
    code = tt.main(["--no-follow", str(base), "--out", str(out)])
    assert code == 0
    recs = _read_jsonl(out)
    assert recs and any(r.get("op") == "ADD" for r in recs)


def test_trace_tail_batch_reads_rotated(tmp_path: Path):
    # Create a base and one rotated by copying
    base = tmp_path / "rot.jsonl"
    base.write_text('{"a":1}\n', encoding="utf-8")
    (tmp_path / "rot.jsonl.1").write_text('{"b":2}\n', encoding="utf-8")
    out = tmp_path / "rot_out.jsonl"
    code = tt.main(["--no-follow", "--with-rotated", str(base), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 2


def test_trace_tail_min_ts_ns(tmp_path: Path):
    base = tmp_path / "filter_ts.jsonl"
    base.write_text('{"ts_ns":10,"x":1}\n{"ts_ns":20,"x":2}\n', encoding="utf-8")
    out = tmp_path / "filter_out.jsonl"
    from el.scripts import trace_tail as tt
    code = tt.main(["--no-follow", "--min-ts-ns", "15", str(base), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 1 and json.loads(lines[0])["x"] == 2


def test_trace_tail_since_duration_batch(tmp_path: Path):
    base = tmp_path / "since_tail.jsonl"
    base.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":5000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    out = tmp_path / "since_tail_out.jsonl"
    code = tt.main(["--no-follow", "--since", "2s", str(base), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) == 1 and json.loads(lines[0])["op"] == "B"


def test_trace_tail_batch_stats_snapshot(tmp_path: Path):
    base = tmp_path / "stats_tail.jsonl"
    base.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":3000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    stats_out = tmp_path / "stats_out.jsonl"
    out = tmp_path / "stats_tail_out.jsonl"
    code = tt.main(["--no-follow", "--stats", "--stats-to", str(stats_out), str(base), "--out", str(out)])
    assert code == 0
    # Stats file should have one JSON line with totals and time range
    lines = [ln for ln in stats_out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 1
    snap = json.loads(lines[-1])
    assert snap.get("total") == 2
    assert snap.get("min_ts_ns") == 1000000000
    assert snap.get("max_ts_ns") == 3000000000
    assert snap.get("duration_ns") == 2000000000
    # Emission metadata present
    assert isinstance(snap.get("emitted_ns"), int)
    assert isinstance(snap.get("emitted_at"), str) and "T" in snap.get("emitted_at")


def test_trace_tail_quiet_stats_only(tmp_path: Path):
    base = tmp_path / "quiet_tail.jsonl"
    base.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":3000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    stats_out = tmp_path / "quiet_stats.jsonl"
    out = tmp_path / "quiet_tail_out.jsonl"
    # --quiet suppresses record streaming; stats go to file
    code = tt.main(["--no-follow", "--stats", "--stats-to", str(stats_out), "--quiet", str(base), "--out", str(out)])
    assert code == 0
    # Output file should be empty or only whitespace
    contents = out.read_text(encoding="utf-8")
    assert contents.strip() == ""
    lines = [ln for ln in stats_out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 1
    snap = json.loads(lines[-1])
    assert snap.get("total") == 2


def test_trace_tail_stats_only_alias(tmp_path: Path):
    base = tmp_path / "stats_only.jsonl"
    base.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":3000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    stats_out = tmp_path / "stats_only_out.jsonl"
    out = tmp_path / "stats_only_tail_out.jsonl"
    code = tt.main(["--no-follow", "--stats-only", "--stats-to", str(stats_out), str(base), "--out", str(out)])
    assert code == 0
    assert out.read_text(encoding="utf-8").strip() == ""
    lines = [ln for ln in stats_out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 1 and json.loads(lines[-1]).get("total") == 2


def test_trace_tail_stats_pretty_with_stats_to_writes_json(tmp_path: Path):
    base = tmp_path / "stats_pretty.jsonl"
    base.write_text(
        '{"ts_ns":1000000000,"op":"A"}\n{"ts_ns":3000000000,"op":"B"}\n',
        encoding="utf-8",
    )
    stats_out = tmp_path / "stats_pretty_out.jsonl"
    out = tmp_path / "stats_pretty_tail_out.jsonl"
    code = tt.main(["--no-follow", "--stats", "--stats-pretty", "--stats-to", str(stats_out), str(base), "--out", str(out)])
    assert code == 0
    lines = [ln for ln in stats_out.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert len(lines) >= 1
    snap = json.loads(lines[-1])
    assert snap.get("total") == 2


def test_trace_tail_stats_tag_and_trace_metadata(tmp_path: Path):
    base = tmp_path / "meta_tail.jsonl"
    base.write_text('{"ts_ns":1}\n', encoding="utf-8")
    stats_out = tmp_path / "meta_stats.jsonl"
    code = tt.main(["--no-follow", "--stats", "--stats-to", str(stats_out), "--stats-tag", "sessionA", str(base)])
    assert code == 0
    snap = json.loads([ln for ln in stats_out.read_text(encoding="utf-8").splitlines() if ln.strip()][-1])
    assert snap.get("tag") == "sessionA"
    assert snap.get("trace") == base.name

def test_trace_tail_window_ms_counts_and_rate(tmp_path: Path):
    base = tmp_path / 'tail_win.jsonl'
    # Create 5 records 1s apart in ts_ns: 0s..4s
    recs = []
    for i in range(5):
        recs.append({"ts_ns": i * 1_000_000_000, "x": i})
    base.write_text('\n'.join(json.dumps(r) for r in recs) + '\n', encoding='utf-8')
    stats_out = tmp_path / 'win_stats.jsonl'
    # Batch mode with --no-follow, window=2000ms should count last ~2s relative to max ts (4s)
    # Window covers ts in [2s,4s] => 3 records: 2s,3s,4s
    code = tt.main(['--no-follow', '--since', '10s', '--stats', '--stats-to', str(stats_out), '--window-ms', '2000', str(base)])
    assert code == 0
    lines = [ln for ln in stats_out.read_text(encoding='utf-8').splitlines() if ln.strip()]
    assert lines
    snap = json.loads(lines[-1])
    assert snap.get('window_count') == 3
    # rate_window_per_sec ~= 3 records over 2s -> 1.5/s
    r = float(snap.get('rate_window_per_sec', 0.0))
    assert 1.4 < r < 1.6


def test_trace_tail_ema_rate_snapshot(tmp_path: Path):
    base = tmp_path / 'tail_ema.jsonl'
    # Create 5 records 1s apart in ts_ns: 0s..4s
    recs = []
    for i in range(5):
        recs.append({"ts_ns": i * 1_000_000_000, "x": i})
    base.write_text('\n'.join(json.dumps(r) for r in recs) + '\n', encoding='utf-8')
    stats_out = tmp_path / 'ema_stats.jsonl'
    # Batch mode, compute EMA of instantaneous rates with alpha=0.5
    code = tt.main(['--no-follow', '--since', '10s', '--stats', '--stats-to', str(stats_out), '--ema-alpha', '0.5', str(base)])
    assert code == 0
    lines = [ln for ln in stats_out.read_text(encoding='utf-8').splitlines() if ln.strip()]
    assert lines
    snap = json.loads(lines[-1])
    # EMA field should be present and positive
    rv = float(snap.get('rate_ema_per_sec', 0.0))
    assert rv > 0.0
