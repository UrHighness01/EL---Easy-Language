import os
import subprocess
import sys


def _run_el(code, tmp_path, pure=True):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    if pure:
        env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_operator_countof(tmp_path):
    for pure in (True, False):
        out = _run_el(
            'import operator\nprint(operator.countOf([1,2,1,3,1], 1))\n',
            tmp_path, pure=pure,
        )
        assert out.strip() == "3"


def test_operator_indexof(tmp_path):
    for pure in (True, False):
        out = _run_el(
            'import operator\nprint(operator.indexOf([1,2,3], 2))\n',
            tmp_path, pure=pure,
        )
        assert out.strip() == "1"


def test_operator_indexof_raises_valueerror_when_missing(tmp_path):
    out = _run_el(
        'import operator\n'
        'try:\n'
        '    operator.indexOf([1,2,3], 9)\n'
        'except ValueError:\n'
        '    print("raised")\n',
        tmp_path,
    )
    assert out.strip() == "raised"
