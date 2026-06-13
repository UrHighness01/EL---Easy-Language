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


def test_vm_json_names_includes_vararg_and_kwvar(tmp_path):
    src = tmp_path / 'prog.el'
    src.write_text(
        (
            "def f(a, *rest, **kw):\n"
            "    val = a\n"
            "    return val\n"
            "x = f(1, 2, 3, b=4)\n"
            "print(x)\n"
        )
    )

    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose', '--debug-json-names',
        '--break', ':3', '--debug-commands', 'c', str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    assert out.replace('\r\n', '\n').strip().endswith('1')
    evts = parse_pause_events(err)
    assert evts, f"No pause event found in stderr: {err}"
    evt = evts[-1]
    locs = evt.get('locals', {})
    assert isinstance(locs, dict)
    # Parameter name
    assert 'a' in locs
    # vararg and kwvar should be present by their declared names
    assert 'rest' in locs and 'kw' in locs
    # locals_meta hint if present should indicate names are included
    meta = evt.get('locals_meta')
    if isinstance(meta, dict):
        assert meta.get('names') is True and meta.get('scope') == 'function'
