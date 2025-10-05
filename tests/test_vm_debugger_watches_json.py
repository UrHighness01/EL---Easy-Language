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


def test_vm_watches_in_json_event(tmp_path: Path):
    # Small program with a pause point
    src = tmp_path / 'prog.el'
    src.write_text(
        """
x = 41
print(x + 1)
""".strip()
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--debug-json',
        '--break', ':2',
        '--debug-commands', 'w x; w x+1; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('42')

    evt = parse_first_pause(err)
    assert evt is not None, f"No pause event: {err}"
    # VM includes watches as expr-only entries for now
    ws = evt.get('watches')
    assert isinstance(ws, list) and len(ws) >= 2
    exprs = [w.get('expr') for w in ws]
    assert 'x' in exprs and 'x+1' in exprs
