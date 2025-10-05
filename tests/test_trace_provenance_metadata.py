import json
from pathlib import Path

from el.scripts import trace_tail as tt
from el.scripts import trace_stats as ts


def test_trace_tail_stats_includes_generated_by(tmp_path: Path):
    base = tmp_path / 'prov_tail.jsonl'
    base.write_text('{"ts_ns":1}\n', encoding='utf-8')
    stats_out = tmp_path / 'prov_stats.jsonl'
    code = tt.main(['--no-follow', '--stats', '--stats-to', str(stats_out), str(base)])
    assert code == 0
    lines = [ln for ln in stats_out.read_text(encoding='utf-8').splitlines() if ln.strip()]
    snap = json.loads(lines[-1])
    gb = snap.get('generated_by')
    assert isinstance(gb, dict) and gb.get('tool') == 'trace_tail' and isinstance(gb.get('version'), str)


def test_trace_stats_includes_generated_by(tmp_path: Path):
    base = tmp_path / 'prov_stats.jsonl'
    base.write_text('{"ts_ns":1}\n', encoding='utf-8')
    out = tmp_path / 'prov_stats_out.json'
    code = ts.main([str(base), '--out', str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding='utf-8'))
    gb = obj.get('generated_by')
    assert isinstance(gb, dict) and gb.get('tool') == 'trace_stats' and isinstance(gb.get('version'), str)
