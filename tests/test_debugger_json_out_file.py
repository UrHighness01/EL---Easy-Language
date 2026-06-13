from __future__ import annotations
import json, sys, os, tempfile, subprocess
from pathlib import Path

def _run_cli(args: list[str], cwd: Path | None = None):
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr

def test_vm_json_out_writes_file_and_stderr(tmp_path: Path):
    # Create a simple script with two executable lines to pause twice
    p = tmp_path / 'script.el'
    p.write_text('x = 1\nx = x + 1\n', encoding='utf-8')
    out_file = tmp_path / 'dbg.jsonl'
    rc, out, err = _run_cli([
        'run', str(p),
        '--engine', 'vm',
        '--debug',
        '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'c',
        '--debug-json-out', str(out_file),
    ], cwd=tmp_path)
    assert rc == 0
    # Collect JSON pause events from stderr
    stderr_json = []
    for ln in err.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause' and obj.get('engine') == 'vm':
            stderr_json.append(obj)
    assert len(stderr_json) >= 1
    # File should exist and contain at least two lines identical to stderr head
    assert out_file.exists()
    file_lines = [ln for ln in out_file.read_text(encoding='utf-8').splitlines() if ln.strip()]
    file_json = [json.loads(ln) for ln in file_lines if ln.strip()]
    assert len(file_json) >= 1
    # First event in file should match first event on stderr
    assert file_json[0].get('event') == 'pause' and file_json[0].get('engine') == 'vm'
    assert file_json[0].get('line') == stderr_json[0].get('line')


def test_interp_json_out_writes_file_and_stderr(tmp_path: Path):
    p = tmp_path / 'script.el'
    p.write_text('a = 1\na = a + 1\n', encoding='utf-8')
    out_file = tmp_path / 'dbg_interp.jsonl'
    rc, out, err = _run_cli([
        'run', str(p),
        '--engine', 'interp',
        '--debug',
        '--debug-json', '--debug-json-verbose',
        '--break', ':2',
        '--debug-commands', 'c',
        '--debug-json-out', str(out_file),
    ], cwd=tmp_path)
    assert rc == 0
    stderr_json = []
    for ln in err.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
        except json.JSONDecodeError:
            continue
        if obj.get('event') == 'pause' and obj.get('engine') == 'interp':
            stderr_json.append(obj)
    assert len(stderr_json) >= 1
    assert out_file.exists()
    file_lines = [ln for ln in out_file.read_text(encoding='utf-8').splitlines() if ln.strip()]
    file_json = [json.loads(ln) for ln in file_lines if ln.strip()]
    assert len(file_json) >= 1
    assert file_json[0].get('event') == 'pause' and file_json[0].get('engine') == 'interp'
    assert file_json[0].get('line') == stderr_json[0].get('line')
