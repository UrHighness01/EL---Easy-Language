from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def _write_prog(tmp_path: Path) -> Path:
    src = tmp_path / 'e.el'
    src.write_text('x = 1\nprint(x)\n')
    return src


def test_interpreter_text_mode_invalid_indices_and_help(tmp_path: Path):
    src = _write_prog(tmp_path)
    rc, out, err = _run_cli([
        'run', '--debug', '--break', ':2',
        '--debug-commands', 'bd 99; wd 99; help; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])
    assert rc == 0
    assert '[DBG]' in err
    # invalid index messages
    assert 'invalid breakpoint index' in err
    assert 'invalid watch index' in err
    # help line
    assert 'commands: c, n, s, bt, l, p <expr>, w <expr>, wl, wd N, wc, b <spec>, bl, bd N, bc' in err


def test_vm_text_mode_invalid_indices_and_help(tmp_path: Path):
    src = _write_prog(tmp_path)
    rc, out, err = _run_cli([
        'run', '--engine', 'vm', '--debug', '--break', ':2',
        '--debug-commands', 'bd 99; wd 99; help; c',
        str(src),
    ], cwd=Path(__file__).resolve().parents[1])
    assert rc == 0
    assert '[DBG]' in err
    assert 'invalid breakpoint index' in err
    assert 'invalid watch index' in err
    assert 'commands: c, n, s, bt, l, p <expr>, w <expr>, wl, wd N, wc, b <spec>, bl, bd N, bc' in err
