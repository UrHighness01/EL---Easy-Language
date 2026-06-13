from __future__ import annotations
import json
import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def parse_first_jsonl(stderr_text):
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


def test_vm_verbose_json_pause_event_includes_frames_and_locals(tmp_path):
    # Create a small program with a function to produce frames/locals
    src = tmp_path / 'prog.el'
    src.write_text(
        """
x = 1
def add(a, b):
    sum = a + b
    return sum
y = add(2, 3)
print(y)
""".strip()
    )

    # Run with VM engine and verbose JSON, set a breakpoint at the penultimate line
    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug',
        '--debug-json',
        '--debug-json-verbose',
        '--break', f":{6}",
        '--debug-commands', 'c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # The program should print 5
    assert out.replace('\r\n', '\n').strip().endswith('5')

    evt = parse_first_jsonl(err)
    assert evt is not None, f"No pause event found in stderr: {err}"
    assert evt.get('reason') in {'breakpoint', 'step', 'next', 'pause'}
    # Verbose mode should include frames and locals
    assert 'frames' in evt and isinstance(evt['frames'], list)
    assert 'locals' in evt and isinstance(evt['locals'], dict)
    # The top frame should reference our file
    assert Path(evt.get('file', '')).name == src.name
