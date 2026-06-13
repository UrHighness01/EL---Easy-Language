from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path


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


def test_vm_json_mode_dynamic_b_command_triggers_break(tmp_path):
    src = tmp_path / 'prog.el'
    src.write_text("a = 1\nb = 2\nprint(a + b)\n")

    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        # Only provide the breakpoint via debug-commands
        '--debug-commands', 'b :2; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('3')
    evts = parse_pause_events(err)
    assert evts, f"No pause events found: {err}"
    first = evts[0]
    # Expect a breakpoint pause at line 2
    assert first.get('reason') == 'breakpoint'
    assert int(first.get('line', 0)) == 2
