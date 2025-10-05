from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def parse_first_pause(stderr_text: str):
    for line in stderr_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            return obj
    return None


def test_vm_bl_includes_breakpoints_array(tmp_path: Path):
    # Simple program with at least one executable line to pause on
    src = tmp_path / 'prog.el'
    src.write_text(
        (
            """
x = 1
print(x)
"""
        ).strip()
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--debug-json',
        '--break', ':2',
        '--debug-commands', 'bl; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    evt = parse_first_pause(err)
    assert evt is not None, f"No pause event: {err}"
    # Should include 'breakpoints' when 'bl' is requested
    bps = evt.get('breakpoints')
    assert isinstance(bps, list) and len(bps) >= 1
    first = bps[0]
    assert isinstance(first, dict)
    assert first.get('index') == 1
    # File may be absolute; only check filename and line number
    assert str(first.get('file', '')).replace('\\', '/').endswith('/prog.el')
    assert 'line' in first and isinstance(first['line'], int)
    assert first['line'] == 2
