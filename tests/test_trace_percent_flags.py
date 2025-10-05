import json
from pathlib import Path

from el.scripts import trace_grep as tg
from el.scripts import trace_stats as ts


def _write_jsonl(path: Path, objs):
    with path.open('w', encoding='utf-8') as f:
        for o in objs:
            f.write(json.dumps(o, ensure_ascii=False) + '\n')


def test_trace_grep_percent_with_count_by(tmp_path: Path):
    base = tmp_path / 'p.jsonl'
    _write_jsonl(base, [
        {"ts_ns": 1, "op": "A"},
        {"ts_ns": 2, "op": "A"},
        {"ts_ns": 3, "op": "B"},
    ])
    out = tmp_path / 'out.jsonl'
    code = tg.main(['--count-by', 'op', '--percent', str(base), '--out', str(out)])
    assert code == 0
    lines = [ln for ln in out.read_text(encoding='utf-8').splitlines() if ln.strip()]
    arr = json.loads(lines[0])
    assert isinstance(arr, list)
    # Expect two rows with percent ~ 66.66 and ~ 33.33
    percents = sorted(round(r.get('percent', 0.0), 2) for r in arr)
    assert len(percents) == 2 and abs(sum(percents) - 100.0) < 0.1


def test_trace_stats_percent_with_count_by(tmp_path: Path):
    base = tmp_path / 's.jsonl'
    _write_jsonl(base, [
        {"ts_ns": 1, "op": "A"},
        {"ts_ns": 2, "op": "A"},
        {"ts_ns": 3, "op": "B"},
    ])
    out = tmp_path / 'sout.json'
    code = ts.main([str(base), '--count-by', 'op', '--percent', '--out', str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding='utf-8'))
    counts = obj.get('counts')
    assert isinstance(counts, list)
    percents = sorted(round(r.get('percent', 0.0), 2) for r in counts)
    assert len(percents) == 2 and abs(sum(percents) - 100.0) < 0.1


def test_trace_grep_sum_and_sum_percent(tmp_path: Path):
    base = tmp_path / 'sum.jsonl'
    # Two groups A (values 2+2) and B (value 1)
    _write_jsonl(base, [
        {"ts_ns": 1, "op": "A", "v": 2},
        {"ts_ns": 2, "op": "A", "v": 2},
        {"ts_ns": 3, "op": "B", "v": 1},
    ])
    out = tmp_path / 'sum_out.jsonl'
    from el.scripts import trace_grep as tg
    code = tg.main(['--count-by', 'op', '--sum', 'v', '--sum-percent', str(base), '--out', str(out)])
    assert code == 0
    rows = json.loads(out.read_text(encoding='utf-8').splitlines()[0])
    assert isinstance(rows, list)
    # A should have larger sum_percent than B
    m = {r['value']: r for r in rows}
    assert m['A']['sum'] == 4.0
    assert m['B']['sum'] == 1.0
    assert m['A']['sum_percent'] > m['B']['sum_percent']


def test_trace_stats_count_by_with_sum_includes_sum(tmp_path: Path):
    base = tmp_path / 'stats_sum.jsonl'
    _write_jsonl(base, [
        {"ts_ns": 1, "op": "A", "v": 2},
        {"ts_ns": 2, "op": "A", "v": 2},
        {"ts_ns": 3, "op": "B", "v": 1},
    ])
    out = tmp_path / 'stats_sum_out.json'
    from el.scripts import trace_stats as ts
    code = ts.main([str(base), '--count-by', 'op', '--sum', 'v', '--out', str(out)])
    assert code == 0
    obj = json.loads(out.read_text(encoding='utf-8'))
    rows = obj.get('counts')
    assert isinstance(rows, list)
    # Sums should be present per group
    m = { (tuple(r['value']) if isinstance(r['value'], list) else r['value']): r for r in rows }
    assert m['A']['sum'] == 4.0
    assert m['B']['sum'] == 1.0
    # Now request sum-percent and ensure it's present and sums to ~100
    out2 = tmp_path / 'stats_sum_out2.json'
    code = ts.main([str(base), '--count-by', 'op', '--sum', 'v', '--sum-percent', '--out', str(out2)])
    assert code == 0
    obj2 = json.loads(out2.read_text(encoding='utf-8'))
    rows2 = obj2.get('counts')
    assert isinstance(rows2, list)
    m2 = { (tuple(r['value']) if isinstance(r['value'], list) else r['value']): r for r in rows2 }
    assert 'sum_percent' in m2['A'] and 'sum_percent' in m2['B']
    tot = round(m2['A']['sum_percent'] + m2['B']['sum_percent'], 2)
    assert abs(tot - 100.0) < 0.1


def test_trace_grep_sort_by_sum_changes_order(tmp_path: Path):
    base = tmp_path / 'sort_by.jsonl'
    # Intentionally set counts opposite of sums
    # Group X: 3 records with small sum; Group Y: 1 record with large sum
    objs = [
        {"ts_ns": 1, "g": "X", "val": 1},
        {"ts_ns": 2, "g": "X", "val": 1},
        {"ts_ns": 3, "g": "X", "val": 1},
        {"ts_ns": 4, "g": "Y", "val": 10},
    ]
    _write_jsonl(base, objs)
    out = tmp_path / 'sort_by_out.jsonl'
    from el.scripts import trace_grep as tg
    # Default prefers sum when --sum is used; Y should come first
    code = tg.main(['--count-by', 'g', '--sum', 'val', str(base), '--out', str(out)])
    assert code == 0
    rows = json.loads(out.read_text(encoding='utf-8').splitlines()[0])
    assert rows[0]['value'] == 'Y'
    # Force sorting by count; X should come first
    out2 = tmp_path / 'sort_by_out2.jsonl'
    code = tg.main(['--count-by', 'g', '--sum', 'val', '--sort-by', 'count', str(base), '--out', str(out2)])
    assert code == 0
    rows2 = json.loads(out2.read_text(encoding='utf-8').splitlines()[0])
    assert rows2[0]['value'] == 'X'
