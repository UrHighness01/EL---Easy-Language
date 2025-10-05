from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def test_vm_text_mode_print_and_watches(tmp_path: Path):
    # Program with a loop to exercise expressions and watches at a pause
    src = tmp_path / 'w.el'
    src.write_text(
        'i = 0\n'
        'while i < 3:\n'
        '    i = i + 1\n'
        'print(i)\n'
    )

    # Break at the while header (line 2), evaluate an expression and add+list watches, then continue
    rc, out, err = _run_cli([
        'run', '--engine', 'vm',
        '--debug', '--break', ':2',
        '--debug-commands', 'p i+10; w i; wl; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])

    assert rc == 0
    # Program should print 3 eventually
    assert out.replace('\r\n', '\n').strip().endswith('3')

    # Text mode: should include prompt and evaluate the print expression at least once
    assert '[DBG]' in err
    # Should show the value of i+10 (first pause before increment, i is 0 => 10)
    assert '10' in err
    # Watch listing should include the watch we added
    assert 'added watch: i' in err
    assert '  1: i' in err or '1: i' in err
