from pathlib import Path
import json
import sys
import subprocess
import os


def run_cli(args, input_text=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    env = os.environ.copy()
    cwd = Path(__file__).resolve().parents[1]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if input_text is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(input=input_text.encode('utf-8') if input_text is not None else None, timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_json_summary_only(tmp_path: Path):
    # Create a temp file with a simple lint error
    f = tmp_path / 'bad.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['lint', '--format=json', '--json-summary-only', str(f)])
    assert code == 1
    data = json.loads(out)
    assert isinstance(data, dict)
    # Should have only summary keys
    assert 'by_level' in data and 'total' in data and 'diagnostics' not in data
    assert data['by_level']['error'] >= 1
    assert data['total'] >= 1


def test_json_summary_wrapped(tmp_path: Path):
    f = tmp_path / 'bad2.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['lint', '--format=json', '--json-summary', str(f)])
    assert code == 1
    data = json.loads(out)
    assert isinstance(data, dict) and 'summary' in data and 'diagnostics' in data
