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


def test_vm_condition_error_included_on_eval_failure(tmp_path: Path):
    # Breakpoint condition references an undefined name to force an evaluation error.
    src = tmp_path / 'prog.el'
    src.write_text(
        (
            """
print(1)
"""
        ).strip()
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--debug-json',
        '--break', ':1?y>0',
        '--debug-commands', 'c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Stdout should contain the printed value
    assert out.replace('\r\n', '\n').strip().endswith('1')

    evt = parse_first_pause(err)
    assert evt is not None, f"No pause event: {err}"
    # Condition is echoed back
    assert evt.get('condition') == 'y>0'
    # And an evaluation error is included by the VM
    assert 'condition_error' in evt and isinstance(evt['condition_error'], str) and evt['condition_error']
