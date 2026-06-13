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


def test_vm_verbose_json_includes_named_upvalues_when_flag_enabled(tmp_path):
    # Program with a closure capturing an outer local 'y'
    src = tmp_path / 'prog.el'
    src.write_text(
        (
            "def outer():\n"
            "    y = 10\n"
            "    def inner(x):\n"
            "        t = x + y\n"
            "        return t\n"
            "    print(inner(5))\n"
            "outer()\n"
        )
    )

    # Break early in the module and dynamically add a breakpoint inside inner() before continuing
    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose', '--debug-json-names',
    # Break on a reliably executable line inside inner() (the return)
    '--break', ':5',
        '--debug-commands', 'c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Program prints 15
    assert out.replace('\r\n', '\n').strip().endswith('15')
    evts = parse_pause_events(err)
    assert evts, f"No pause events found in stderr: {err}"
    # The last pause should be inside inner(); verify locals carry both param and upvalue names
    evt = evts[-1]
    locs = evt.get('locals', {})
    assert isinstance(locs, dict)
    assert 'x' in locs and 'y' in locs
    assert locs['x'] == 5 and locs['y'] == 10
