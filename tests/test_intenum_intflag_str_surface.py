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


def test_intenum_str_is_bare_int_not_name(tmp_path):
    # Since Python 3.11, IntEnum's str() is the real int.__str__ (just
    # the underlying number) - unlike plain Enum's "Owner.NAME" - even
    # though repr() still shows the name-based "<Owner.NAME: value>".
    out = _run_el(
        """
from enum import IntEnum

class Color(IntEnum):
    RED = 1

print(str(Color.RED))
print(Color.RED)
print(repr(Color.RED))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["1", "1", "<Color.RED: 1>"]


def test_intflag_combo_str_is_bare_int_not_name(tmp_path):
    # IntFlag is a genuine int subclass too, so a combined flag's str()
    # is also the bare sum, not the Flag-style "Owner.A|B" name format
    # (which only plain Flag - not int-mixed-in IntFlag - still shows).
    out = _run_el(
        """
from enum import IntFlag

class Perm(IntFlag):
    R = 4
    W = 2

p = Perm.R | Perm.W
print(str(p))
print(p)
print(repr(p))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["6", "6", "<Perm.R|W: 6>"]
