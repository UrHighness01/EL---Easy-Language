import os
import subprocess
import sys

import pytest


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


def test_strenum_isinstance_str(tmp_path):
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"
    GREEN = "green"

print(isinstance(Color.RED, str))
""",
        tmp_path,
    )
    assert out.strip() == "True"


def test_intenum_isinstance_int(tmp_path):
    out = _run_el(
        """
from enum import IntEnum

class Priority(IntEnum):
    LOW = 1
    HIGH = 2

print(isinstance(Priority.LOW, int))
""",
        tmp_path,
    )
    assert out.strip() == "True"


def test_plain_enum_not_isinstance_str_or_int(tmp_path):
    out = _run_el(
        """
from enum import Enum

class Color(Enum):
    RED = 1

print(isinstance(Color.RED, str))
print(isinstance(Color.RED, int))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["False", "False"]


def test_intflag_isinstance_int(tmp_path):
    out = _run_el(
        """
from enum import IntFlag

class Perm(IntFlag):
    READ = 1
    WRITE = 2

print(isinstance(Perm.READ, int))
""",
        tmp_path,
    )
    assert out.strip() == "True"
