from __future__ import annotations
import subprocess
import sys
from pathlib import Path
import pytest


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


@pytest.mark.parametrize("engine", ["interp", "vm"])
def test_unknown_command_message(engine: str, tmp_path: Path):
    src = tmp_path / 'p.el'
    src.write_text("x = 1\nprint(x)")
    args = ['run', '--debug', '--break', ':2', '--debug-commands', 'xyz; c', str(src)]
    if engine == 'vm':
        args.insert(2, '--engine')
        args.insert(3, 'vm')
    rc, out, err = _run_cli(args, cwd=Path(__file__).resolve().parents[1])
    assert rc == 0
    # Should include the unified unknown command message
    assert 'Unknown command. Use c, n, s, bt, l, p <expr>, w <expr>.' in err.replace('\r\n', '\n')
