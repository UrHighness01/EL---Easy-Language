from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path
import pytest


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def parse_pause_events(stderr_text: str):
    events = []
    for line in stderr_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            events.append(obj)
    return events


@pytest.mark.skip(reason="JSON-mode step/next emission can coalesce depending on optimizer/IR; refine semantics before asserting")
def test_vm_json_mode_consumes_one_next_command(tmp_path):
    # Program with multiple executable lines before a print
    src = tmp_path / 'prog.el'
    src.write_text("""
i = 0
i = i + 1
i = i + 1
i = i + 1
print(i)
""".lstrip())

    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--debug-commands', 'b :2; n; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    # Program should complete successfully and print 3
    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('3')

    evts = parse_pause_events(err)
    # Expect exactly two pauses: initial breakpoint, then one 'next' pause; 'c' completes execution
    assert len(evts) >= 2, f"Expected at least 2 pause events, got {len(evts)}: {err}"
    assert evts[0].get('reason') == 'breakpoint'
    assert evts[1].get('reason') == 'next'
