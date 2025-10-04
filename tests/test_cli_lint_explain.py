from pathlib import Path
import sys, subprocess, os
from pathlib import Path
def run_cli(args, input_text=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    env = os.environ.copy()
    cwd = Path(__file__).resolve().parents[1]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if input_text is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(input=input_text.encode('utf-8') if input_text is not None else None, timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')
import json


def test_cli_lint_explain_text():
    code, out, err = run_cli(['lint', '--explain', 'L1001'])
    assert code == 0
    assert 'L1001' in out and 'Undefined name' in out


def test_cli_lint_explain_json():
    code, out, err = run_cli(['lint', '--format=json', '--explain', 'L3009'])
    assert code == 0
    data = json.loads(out)
    assert data.get('code') == 'L3009'
    assert 'Zero slice step' in data.get('description', '')


def test_cli_lint_explain_unknown():
    code, out, err = run_cli(['lint', '--explain', 'L9999'])
    assert code == 0
    assert 'Unknown rule code' in out
