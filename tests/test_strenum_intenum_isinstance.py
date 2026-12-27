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


def test_strenum_supports_string_concatenation(tmp_path):
    # StrEnum members are real str subclasses in Python, so they support
    # string concatenation on both sides, like any other str.
    out = _run_el(
        """
from enum import StrEnum

class Color(StrEnum):
    RED = "red"
    GREEN = "green"

print(Color.RED + "dish")
print("very " + Color.RED)
print(Color.RED + Color.GREEN)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["reddish", "very red", "redgreen"]


def test_plain_enum_add_still_rejected(tmp_path):
    # A plain (non-int, non-str) Enum member must still reject `+`, like
    # real Python raises TypeError for unsupported operand types.
    out = _run_el(
        """
from enum import Enum

class Color(Enum):
    RED = 1

try:
    Color.RED + 1
    print("no error")
except TypeError:
    print("TypeError")
""",
        tmp_path,
    )
    assert out.strip() == "TypeError"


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
