import os
import subprocess
import sys


def _run_el(code, tmp_path):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_warn_prints_to_stderr(tmp_path):
    script = tmp_path / "probe.el"
    script.write_text('import warnings\nwarnings.warn("careful")\n')
    env = dict(os.environ)
    env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env,
        cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    assert "careful" in result.stderr


def test_catch_warnings_record_collects_warnings(tmp_path):
    out = _run_el(
        """
import warnings

with warnings.catch_warnings(record=true) as w:
    warnings.simplefilter("always")
    warnings.warn("one")
    warnings.warn("two")
    print(len(w))
    print(str(w[0].message))
    print(str(w[1].message))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["2", "one", "two"]


def test_ignore_filter_suppresses_warnings(tmp_path):
    script = tmp_path / "probe.el"
    script.write_text(
        'import warnings\n'
        'warnings.simplefilter("ignore")\n'
        'warnings.warn("should not print")\n'
        'print("done")\n'
    )
    env = dict(os.environ)
    env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env,
        cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    assert "should not print" not in result.stderr
    assert result.stdout.strip() == "done"
