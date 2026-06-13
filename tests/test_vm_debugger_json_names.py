from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def parse_pause_events(stderr_text):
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


def test_vm_verbose_json_includes_named_locals_when_flag_enabled(tmp_path):
    # Program with parameters and locals to verify names
    src = tmp_path / 'prog.el'
    src.write_text(
        """
def add(a, b):
    sum = a + b
    return sum
x = add(2, 3)
print(x)
""".strip()
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose', '--debug-json-names',
        '--break', ':3', '--debug-commands', 'c', str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('5')
    evts = parse_pause_events(err)
    assert evts, f"No pause events found in stderr: {err}"
    # Expect the last event to be from stepping into the function 'add'
    last = evts[-1]
    assert 'locals' in last and isinstance(last['locals'], dict)
    # Inside function add: expect named locals a and b
    assert 'a' in last['locals'] and 'b' in last['locals']
