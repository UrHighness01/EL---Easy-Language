import json
from pathlib import Path

import pytest

from el.scripts import trace_grep as tg
from el.scripts import trace_stats as ts
from el.scripts import trace_tail as tt


def _load_schema(name: str):
    root = Path(__file__).resolve().parents[1]
    schema_path = root / 'docs' / 'schemas' / name
    return json.loads(schema_path.read_text(encoding='utf-8'))


def _maybe_get_validator():
    try:
        import jsonschema  # type: ignore
    except Exception:
        pytest.skip("jsonschema not installed; skipping schema validation tests")
    return jsonschema


def test_trace_grep_aggregated_schema_wrapped(tmp_path: Path):
    jsonschema = _maybe_get_validator()
    # Prepare a small input and produce a wrapped aggregated output
    p = tmp_path / 'grep_in.jsonl'
    p.write_text('\n'.join([
        '{"ts_ns":1, "g":"X", "v":2}',
        '{"ts_ns":2, "g":"Y", "v":3}',
        '{"ts_ns":3, "g":"X", "v":5}',
    ]) + '\n', encoding='utf-8')
    out = tmp_path / 'grep_out.json'
    code = tg.main(['--count-by', 'g', '--sum', 'v', '--stats-tag', 'S1', str(p), '--out', str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding='utf-8').splitlines()[0])
    schema = _load_schema('trace-grep-aggregated.schema.json')
    jsonschema.validate(instance=obj, schema=schema)


def test_trace_stats_schema(tmp_path: Path):
    jsonschema = _maybe_get_validator()
    base = tmp_path / 'stats_in.jsonl'
    base.write_text('\n'.join([
        '{"ts_ns": 1, "op": "A"}',
        '{"ts_ns": 2, "op": "A"}',
        '{"ts_ns": 3, "op": "B"}',
    ]) + '\n', encoding='utf-8')
    out = tmp_path / 'stats_out.json'
    code = ts.main([str(base), '--count-by', 'op', '--percent', '--out', str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding='utf-8'))
    schema = _load_schema('trace-stats.schema.json')
    jsonschema.validate(instance=obj, schema=schema)


def test_trace_tail_snapshot_schema(tmp_path: Path):
    jsonschema = _maybe_get_validator()
    base = tmp_path / 'tail_in.jsonl'
    base.write_text('{"ts_ns": 1}\n', encoding='utf-8')
    stats_out = tmp_path / 'tail_stats.jsonl'
    code = tt.main(['--no-follow', '--stats', '--stats-to', str(stats_out), str(base)])
    assert code == 0
    lines = [ln for ln in stats_out.read_text(encoding='utf-8').splitlines() if ln.strip()]
    snap = json.loads(lines[-1])
    schema = _load_schema('trace-tail-snapshot.schema.json')
    jsonschema.validate(instance=snap, schema=schema)
