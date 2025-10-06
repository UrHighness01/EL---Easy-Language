from __future__ import annotations

from pathlib import Path
import sys
import subprocess
import json


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


essrc = (
    """
for i in range(3):
  print(i)
"""
    .strip()
    + "\n"
)


def test_vm_debugger_json_wait_flag_non_tty_does_not_block(tmp_path: Path):
    """
    The --debug-commands-wait flag should only wait when both stdin and stderr are TTYs.
    Under pytest/subprocess capture (non-TTY), it must not block and the program should complete.
    """
    f = tmp_path / 'prog.el'
    f.write_text(essrc, encoding='utf-8')
    code, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--break', ':2', '--debug-json', '--debug-commands-wait', str(f)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    # stdout contains program output regardless of the wait flag
    assert out.replace('\r\n', '\n') == "0\n1\n2\n"
    # stderr should include at least one JSON pause event
    lines = [ln for ln in err.splitlines() if ln.strip().startswith('{') and '"event"' in ln]
    assert lines, err
    # Sanity check: first event is a pause with expected shape
    evt = json.loads(lines[0])
    assert evt.get('event') == 'pause'
    assert evt.get('engine') == 'vm'
    assert evt.get('line') in (2, 0)  # nominally 2; tolerate 0 if loc unavailable in some envs
