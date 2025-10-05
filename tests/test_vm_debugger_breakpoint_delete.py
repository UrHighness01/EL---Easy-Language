from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def parse_pause_events(stderr_text: str):
    evts = []
    for line in stderr_text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            evts.append(obj)
    return evts


def test_vm_bd_removes_preinstalled_breakpoint(tmp_path: Path):
    # Program with two print lines; set two breakpoints and delete the first via debug_commands
    src = tmp_path / 'prog.el'
    src.write_text(
        """
print(1)
print(2)
""".strip()
    )

    # Preinstall two breakpoints, then remove the first with 'bd 1' and continue
    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json',
        '--break', ':1', '--break', ':2',
        '--debug-commands', 'bd 1;c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Both prints should execute
    assert out.replace('\r\n', '\n').strip().splitlines() == ['1', '2']

    # We should only see a pause at line 2, since line 1 was removed by bd 1
    evts = parse_pause_events(err)
    assert evts, f"No pause events captured; stderr=\n{err}"
    lines = [e.get('line') for e in evts]
    assert 2 in lines
    assert 1 not in lines
