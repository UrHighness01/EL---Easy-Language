from __future__ import annotations
import json, os, sys, subprocess
from pathlib import Path


def _run_cli(args: list[str], cwd: Path | None = None, env: dict | None = None):
    env_vars = os.environ.copy()
    if env:
        env_vars.update(env)
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd, env=env_vars)
    return proc.returncode, proc.stdout, proc.stderr


def _collect_pause(stderr: str):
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


def test_env_paths_posix_interp(tmp_path: Path):
    src = tmp_path / 'p.el'
    src.write_text('x=1\nx=x+1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'interp',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':2', '--debug-commands', 'c',
    ], cwd=tmp_path, env={'EL_DEBUG_JSON_PATHS': 'posix'})
    assert rc == 0
    ev = _collect_pause(err)
    assert ev is not None
    assert '/' in ev.get('file', '') and '\\' not in ev.get('file', '')


def test_env_paths_posix_vm(tmp_path: Path):
    src = tmp_path / 'p.el'
    src.write_text('x=1\nx=x+1\n', encoding='utf-8')
    rc, out, err = _run_cli([
        'run', str(src),
        '--engine', 'vm',
        '--debug', '--debug-json', '--debug-json-verbose',
        '--break', ':2', '--debug-commands', 'c',
    ], cwd=tmp_path, env={'EL_DEBUG_JSON_PATHS': 'posix'})
    assert rc == 0
    ev = _collect_pause(err)
    assert ev is not None
    assert '/' in ev.get('file', '') and '\\' not in ev.get('file', '')
