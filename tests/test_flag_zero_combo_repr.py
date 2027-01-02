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


CODE = """
from enum import Flag, auto

class Perm(Flag):
    R = auto()
    W = auto()

combo = Perm.R & Perm.W
print(str(combo))
print(repr(combo))
"""


def test_flag_zero_combo_str_and_repr_have_no_fake_name(tmp_path):
    # A Flag combination with no set bits (e.g. disjoint members ANDed
    # together) has no name at all in real Python - str() is
    # "Owner(0)" and repr() is "<Owner: 0>", not the wrong
    # "Owner.0"/"<Owner.0: 0>" (there is no member literally named "0").
    out = _run_el(CODE, tmp_path, pure_stdlib=True)
    assert out.strip().splitlines() == ["Perm(0)", "<Perm: 0>"]


def test_flag_zero_combo_non_pure_stdlib(tmp_path):
    out = _run_el(CODE, tmp_path, pure_stdlib=False)
    assert out.strip().splitlines() == ["Perm(0)", "<Perm: 0>"]
