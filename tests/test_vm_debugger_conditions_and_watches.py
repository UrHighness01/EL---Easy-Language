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


def test_vm_conditional_break_and_watch_values(tmp_path: Path):
    # Program where the watch values and condition can be evaluated
    src = tmp_path / 'prog.el'
    src.write_text(
        (
            """
x = 42
print(x + 1)
"""
        ).strip()
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--debug-json',
        '--break', ':2?x>41',
        '--debug-commands', 'w x; w x+1; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('43')

    evt = parse_first_pause(err)
    assert evt is not None, f"No pause event: {err}"
    # Should include evaluated watch values now
    ws = evt.get('watches')
    assert isinstance(ws, list) and len(ws) >= 2
    by_expr = {w.get('expr'): w for w in ws}
    assert 'x' in by_expr and 'x+1' in by_expr
    assert by_expr['x'].get('value') == 42
    assert by_expr['x+1'].get('value') == 43
    # Condition was provided and should be included
    assert evt.get('condition') == 'x>41'
