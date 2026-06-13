from __future__ import annotations
import json, sys, subprocess
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def _collect_pause_events(stderr: str):
    events = []
    for ln in stderr.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause':
            events.append(obj)
    return events


def test_interp_debugger_json_paths_posix_normalizes_file(tmp_path: Path):
    src = tmp_path / 'prog.el'
    src.write_text('x = 1\nx = x + 1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'interp',
        '--debug',
        '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'c',
        '--debug-json-paths', 'posix',
    ], cwd=tmp_path)
    assert rc == 0
    events = _collect_pause_events(err)
    assert events, 'expected at least one pause event'
    ev = events[0]
    assert '/' in ev.get('file', ''), 'expected forward slashes in file path'
    assert '\\' not in ev.get('file', ''), 'did not expect backslashes in file path'
    frames = ev.get('frames') or []
    for fr in frames:
        fpath = fr.get('file') or ''
        assert '/' in fpath and '\\' not in fpath


def test_vm_debugger_json_paths_posix_normalizes_file(tmp_path: Path):
    src = tmp_path / 'prog.el'
    src.write_text('x = 1\nx = x + 1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'vm',
        '--debug',
        '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'c',
        '--debug-json-paths', 'posix',
    ], cwd=tmp_path)
    assert rc == 0
    events = _collect_pause_events(err)
    assert events, 'expected at least one pause event'
    ev = events[0]
    assert '/' in ev.get('file', ''), 'expected forward slashes in file path'
    assert '\\' not in ev.get('file', ''), 'did not expect backslashes in file path'
    frames = ev.get('frames') or []
    for fr in frames:
        fpath = fr.get('file') or ''
        assert '/' in fpath and '\\' not in fpath
