from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def test_vm_text_mode_breakpoint_list_output(tmp_path: Path):
    # Simple program with two lines; we will break at line 2
    src = tmp_path / 'p.el'
    src.write_text('x = 1\nprint(x)\n')

    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--break', ':2',
        '--debug-commands', 'bl; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Interactive text mode should not emit JSON pause events
    assert '"event":"pause"' not in err
    # Should include a human-readable prompt and a breakpoint listing
    assert '[DBG]' in err
    # Either a simple list of items or explicit no-breakpoints message
    assert '<no breakpoints>' in err or f':{2}' in err
    # The listing should mention the file and line 2
    assert f':{2}' in err
