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


def test_collections_namedtuple_fields_is_tuple(tmp_path):
    out = _run_el(
        """
from collections import namedtuple

P = namedtuple("P", "x y")
p = P(1, 2)
print(p._fields)
print(type(p._fields) == "tuple")
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["('x', 'y')", "True"]


def test_typing_namedtuple_class_fields_is_tuple(tmp_path):
    out = _run_el(
        """
from typing import NamedTuple

class Q(NamedTuple):
    x: int
    y: int

q = Q(1, 2)
print(q._fields)
print(type(q._fields) == "tuple")
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["('x', 'y')", "True"]
