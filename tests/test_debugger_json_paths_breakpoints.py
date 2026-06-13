from __future__ import annotations
import json, sys, subprocess
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def _first_pause(stderr: str):
    for ln in stderr.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            return obj
    return None


def test_breakpoint_listing_paths_are_normalized_interp(tmp_path: Path):
    src = tmp_path / 'bp.el'
    src.write_text('x=1\nx=x+1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'interp',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'bl; c',
        '--debug-json-paths', 'posix',
    ], cwd=tmp_path)
    assert rc == 0
    ev = _first_pause(err)
    assert ev is not None and isinstance(ev, dict)
    bps = ev.get('breakpoints') or []
    assert bps, 'expected breakpoints list'
    for bp in bps:
        f = (bp.get('file') or '')
        assert '/' in f and '\\' not in f


def test_breakpoint_listing_paths_are_normalized_vm(tmp_path: Path):
    src = tmp_path / 'bp.el'
    src.write_text('x=1\nx=x+1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'bl; c',
        '--debug-json-paths', 'posix',
    ], cwd=tmp_path)
    assert rc == 0
    ev = _first_pause(err)
    assert ev is not None and isinstance(ev, dict)
    bps = ev.get('breakpoints') or []
    assert bps, 'expected breakpoints list'
    for bp in bps:
        f = (bp.get('file') or '')
        assert '/' in f and '\\' not in f
