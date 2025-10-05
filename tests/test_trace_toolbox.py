from __future__ import annotations

import sys
from subprocess import run, PIPE
import json
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "args, expected_parts",
    [
        (
            [
                "scripts/trace_toolbox.py",
                "--dry-run",
                "top-ops",
                "--top",
                "5",
                "--format",
                "csv",
                "--no-header",
                "trace.jsonl",
            ],
            ["-m el.scripts.trace_grep", "--count-by op", "--top 5", "--percent", "--format csv", "--no-header", "trace.jsonl"],
        ),
        (
            [
                "scripts/trace_toolbox.py",
                "--dry-run",
                "sum-by",
                "--group-by",
                "fn",
                "--sum-field",
                "dur_ns",
                "--sum-percent",
                "trace.jsonl",
            ],
            ["-m el.scripts.trace_grep", "--count-by fn", "--sum dur_ns", "--sort-by sum", "--sum-percent", "trace.jsonl"],
        ),
    ],
)
def test_trace_toolbox_dry_run(args, expected_parts):
    proc = run([sys.executable, *args], stdout=PIPE, stderr=PIPE, text=True, check=False)
    out = proc.stdout.strip()
    for part in expected_parts:
        assert part in out


def test_trace_toolbox_recipes_outputs():
    proc = run([sys.executable, "scripts/trace_toolbox.py", "recipes"], stdout=PIPE, stderr=PIPE, text=True, check=False)
    out = proc.stdout
    assert "--count-by op --top 10 --percent" in out
    assert "--count-by fn --sum dur_ns --sum-percent" in out
    assert "--stats --stats-pretty --window-ms" in out


def test_trace_toolbox_tail_window_dry_run():
    proc = run(
        [
            sys.executable,
            "scripts/trace_toolbox.py",
            "--dry-run",
            "tail-window",
            "--no-follow",
            "--since",
            "10s",
            "--stats-pretty",
            "--window-ms",
            "30000",
            "--ema-alpha",
            "0.5",
            "trace.jsonl",
        ],
        stdout=PIPE,
        stderr=PIPE,
        text=True,
        check=False,
    )
    out = proc.stdout.strip()
    for part in [
        "-m el.scripts.trace_tail",
        "--no-follow",
        "--since 10s",
        "--stats",
        "--stats-pretty",
        "--window-ms 30000",
        "--ema-alpha 0.5",
        "trace.jsonl",
    ]:
        assert part in out


def test_trace_toolbox_compose_dry_run_basic():
    proc = run(
        [
            sys.executable,
            "scripts/trace_toolbox.py",
            "--dry-run",
            "compose",
            "--predicate",
            "op==ADD",
            "--count-by",
            "fn",
            "--top",
            "5",
            "trace.jsonl",
        ],
        stdout=PIPE,
        stderr=PIPE,
        text=True,
        check=False,
    )
    out = proc.stdout.strip()
    # Verify pipeline structure and key args are present
    for part in [
        "-m el.scripts.trace_grep",
        "--predicate op==ADD",
        "trace.jsonl",
        "|",
        "-m el.scripts.trace_stats",
        "-",
        "--count-by fn",
        "--top 5",
    ]:
        assert part in out


def test_trace_toolbox_compose_dry_run_with_since_and_sum_csv_no_header():
    proc = run(
        [
            sys.executable,
            "scripts/trace_toolbox.py",
            "--dry-run",
            "compose",
            "--since",
            "10s",
            "--sum-field",
            "dur_ns",
            "--sum-percent",
            "--sort-by",
            "sum",
            "--format",
            "csv",
            "--no-header",
            "trace.jsonl",
        ],
        stdout=PIPE,
        stderr=PIPE,
        text=True,
        check=False,
    )
    out = proc.stdout.strip()
    for part in [
        "-m el.scripts.trace_grep",
        "--since 10s",
        "trace.jsonl",
        "|",
        "-m el.scripts.trace_stats",
        "-",
        "--sum dur_ns",
        "--sum-percent",
        "--sort-by sum",
        "--format csv",
        "--no-header",
    ]:
        assert part in out


def test_trace_toolbox_compose_exec_counts_json(tmp_path: Path):
    # Prepare a small trace file with ops
    src = tmp_path / 'trace.jsonl'
    src.write_text('\n'.join([
        '{"ts_ns": 1, "op": "A"}',
        '{"ts_ns": 2, "op": "A"}',
        '{"ts_ns": 3, "op": "B"}',
    ]) + '\n', encoding='utf-8')
    out = tmp_path / 'stats.json'
    # Compose: grep (no filter) -> stats with counts by op, write to out
    proc = run([
        sys.executable,
        'scripts/trace_toolbox.py',
        'compose',
        '--count-by', 'op',
        str(src),
        '--out', str(out),
    ], stdout=PIPE, stderr=PIPE, text=True, check=False)
    assert proc.returncode == 0
    obj = json.loads(out.read_text(encoding='utf-8'))
    # Validate expected shape and values
    assert isinstance(obj, dict) and 'counts' in obj
    rows = obj['counts']
    by = {r['value']: r['count'] for r in rows}
    assert by.get('A') == 2 and by.get('B') == 1
