from __future__ import annotations

from pathlib import Path
import sys
import subprocess
import json


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


essrc = """
def foo():
  x = 10
  print(x)

foo()
""".strip() + "\n"


def test_debugger_json_verbose_includes_frames_and_locals(tmp_path: Path):
    f = tmp_path / 'prog.el'
    f.write_text(essrc, encoding='utf-8')
    code, out, err = _run_cli([
        'run', '--debug', '--break', ':3', '--debug-json', '--debug-json-verbose', '--debug-commands', 'c', str(f)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    # stdout should be program output
    assert out.replace('\r\n', '\n') == "10\n"
    lines = [ln for ln in err.splitlines() if ln.strip().startswith('{') and '"event"' in ln]
    assert lines, err
    evt = json.loads(lines[0])
    assert evt['event'] == 'pause'
    # verbose fields
    assert 'frames' in evt and isinstance(evt['frames'], list)
    assert 'locals' in evt and isinstance(evt['locals'], dict)
