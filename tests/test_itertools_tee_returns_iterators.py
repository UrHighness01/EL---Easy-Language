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


def test_tee_handles_support_next(tmp_path):
    out = _run_el(
        """
from itertools import tee

a, b = tee([1, 2, 3])
print(next(a))
print(list(a))
print(list(b))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["1", "[2, 3]", "[1, 2, 3]"]


def test_tee_handles_advance_independently(tmp_path):
    out = _run_el(
        """
from itertools import tee

a, b = tee([1, 2, 3, 4])
print(next(a), next(a))
print(next(b))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["1 2", "1"]
