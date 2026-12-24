import subprocess
import sys
from pathlib import Path


def run_cli(args, cwd=None, env=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd, env=env)
    out, err = proc.communicate(timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


REPO_ROOT = Path(__file__).resolve().parents[1]


def test_uncaught_raw_python_exception_prints_clean_error(tmp_path: Path):
    prog = tmp_path / 'p.el'
    prog.write_text('x = 1 / 0\n', encoding='utf-8')
    code, out, err = run_cli(['run', str(prog)], cwd=REPO_ROOT)
    assert code == 1
    assert 'Traceback (most recent call last):\n  File "<frozen runpy>"' not in err
    assert 'Error:' in err
    assert 'division by zero' in err


def test_uncaught_el_raise_with_no_matching_except_prints_clean_error(tmp_path: Path):
    prog = tmp_path / 'p.el'
    prog.write_text('raise ValueError("boom")\n', encoding='utf-8')
    code, out, err = run_cli(['run', str(prog)], cwd=REPO_ROOT)
    assert code == 1
    assert 'Traceback (most recent call last):\n  File "<frozen runpy>"' not in err
    assert 'Error:' in err
    assert 'ValueError' in err
    assert 'boom' in err
