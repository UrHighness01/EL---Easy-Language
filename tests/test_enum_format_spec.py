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


def test_intenum_format_with_explicit_spec(tmp_path):
    out = _run_el(
        """
from enum import IntEnum

class Priority(IntEnum):
    LOW = 1
    HIGH = 2

print(f"{Priority.LOW:d}")
print(f"{Priority.HIGH:03d}")
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["1", "002"]


def test_strenum_format_with_explicit_spec(tmp_path):
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"

print(repr(f"{Color.RED:>10}"))
""",
        tmp_path,
    )
    assert out.strip() == "'       red'"
