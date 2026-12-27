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


def test_collections_namedtuple_eq_plain_tuple_true(tmp_path):
    # Real Python's collections.namedtuple instances are real tuple
    # subclasses, so they compare equal to a plain tuple with the
    # same values (but never to a list).
    out = _run_el(
        """
from collections import namedtuple

P = namedtuple("P", "x y")
p = P(1, 2)
print(p == (1, 2))
print((1, 2) == p)
print(p == (1, 3))
print(p == [1, 2])
print(hash(p) == hash((1, 2)))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["True", "True", "False", "False", "True"]


def test_collections_namedtuple_eq_other_namedtuple_still_works(tmp_path):
    out = _run_el(
        """
from collections import namedtuple

P = namedtuple("P", "x y")
Q = namedtuple("Q", "x y")
p = P(1, 2)
q = Q(1, 2)
print(p == q)
print(p == P(1, 2))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["True", "True"]
