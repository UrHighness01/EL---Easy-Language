import os
import subprocess
import sys


def _run_el(code, tmp_path, pure_stdlib=True):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    if pure_stdlib:
        env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_strenum_contains_is_substring_check(tmp_path):
    # StrEnum members are real str subclasses in Python, so `in` does a
    # substring check against the member's value, not a Flag-style
    # bitwise membership check (which only applies to Flag/IntFlag).
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"
    GREEN = "green"

print("ed" in Color.RED)
print("xy" in Color.RED)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["True", "False"]


def test_plain_enum_contains_still_false(tmp_path):
    # A plain (non-Flag, non-StrEnum) Enum member has no meaningful `in`
    # semantics - must stay False, not raise or match substrings.
    out = _run_el(
        """
from enum import Enum

class Color(Enum):
    RED = 1

print(1 in Color.RED)
""",
        tmp_path,
    )
    assert out.strip() == "False"


def test_strenum_len(tmp_path):
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"

print(len(Color.RED))
""",
        tmp_path,
    )
    assert out.strip() == "3"


def test_strenum_indexing_and_slicing(tmp_path):
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"

print(Color.RED[0])
print(Color.RED[1:3])
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["r", "ed"]


def test_strenum_iteration_yields_characters(tmp_path):
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"

for ch in Color.RED:
    print(ch)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["r", "e", "d"]
