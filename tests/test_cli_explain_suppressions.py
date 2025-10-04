import json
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


def test_explain_suppressions_stdin_text():
    src = ("\n\n"
           "if (x):  # ellint: disable=L3026\n"
           "# ellint: disable-next=L3032\n"
           "pass\n"
           "# ellint: file-disable=L3027,L3031\n")
    code, out, err = run_cli(['lint', '--explain-suppressions', '-'], input_text=src)
    assert code in (0, 1, 0)
    # Should include file-disable list
    assert 'file-disable: L3027, L3031' in out or 'file-disable: L3031, L3027' in out
    # Inline disable line should be mapped to original line numbers (2 leading blanks => line 3)
    assert 'disable (inline):' in out
    assert 'line 3: L3026' in out
    # disable-next mapping
    assert 'disable-next:' in out
    assert 'line 4: L3032' in out


def test_explain_suppressions_stdin_json():
    src = ("\n\n"
           "if (x):  # ellint: disable=L3026\n"
           "# ellint: disable-next=L3032\n"
           "pass\n"
           "# ellint: file-disable=L3027,L3031\n")
    code, out, err = run_cli(['lint', '--format=json', '--explain-suppressions', '-'], input_text=src)
    assert code in (0, 1, 0)
    data = json.loads(out)
    assert '<stdin>' in data
    d = data['<stdin>']
    # file-disable should include both codes
    assert sorted(d.get('file_disable') or []) == ['L3027', 'L3031']
    # Line offsets applied: inline disable on logical line 1 -> original line 3
    dis = d.get('disable') or {}
    assert '3' in dis and 'L3026' in dis['3']
    dn = d.get('disable_next') or {}
    assert '4' in dn and 'L3032' in dn['4']
