from __future__ import annotations

from pathlib import Path
import sys
import subprocess
import json


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


essrc = """
for i in range(5):
  print(i)
""".strip() + "\n"


def test_debugger_json_pause_event(tmp_path: Path):
    f = tmp_path / 'prog.el'
    f.write_text(essrc, encoding='utf-8')
    # Break on line 2 (print) and emit JSON events; non-interactive run
    code, out, err = _run_cli([
        'run', '--debug', '--break', ':2', '--debug-json', '--debug-commands', 'c', str(f)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    # stdout should be program output
    assert out.replace('\r\n', '\n') == "0\n1\n2\n3\n4\n"
    # stderr should contain at least one JSON pause event
    lines = [ln for ln in err.splitlines() if ln.strip().startswith('{') and '"event"' in ln]
    assert lines, err
    evt = json.loads(lines[0])
    assert evt['event'] == 'pause'
    assert evt['line'] == 2
    assert evt['reason'] in ('breakpoint', 'step', 'next')
