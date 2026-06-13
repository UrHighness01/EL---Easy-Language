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


def test_debug_commands_file_is_loaded_and_applied(tmp_path: Path):
    src = tmp_path / 'p.el'
    src.write_text("""
print(1)
print(2)
""".lstrip())
    cmds = tmp_path / 'cmds.txt'
    # Set a breakpoint on line 2 and continue; also include an inline command to list breakpoints
    cmds.write_text("b :2; bl")

    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--debug-json', '--debug-json-verbose',
        '--debug-commands-file', str(cmds),
        '--debug-commands', 'c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Both prints should execute
    assert out.replace('\r\n', '\n').strip().endswith('2')

    evts = parse_pause_events(err)
    assert evts, f"No pause events found: {err}"
    first = evts[0]
    assert first.get('reason') == 'breakpoint'
    # Commands file should have applied without interfering with JSON mode
