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


def test_deepcopy_honors_getstate_setstate(tmp_path):
    out = _run_el(
        """
import copy

class SC:
    def __init__(x):
        self.x = x
    def __getstate__():
        return {"x": self.x + 100}
    def __setstate__(state):
        self.x = state["x"]

d = copy.deepcopy(SC(1))
print(d.x)
""",
        tmp_path,
    )
    assert out.strip() == "101"


def test_copy_honors_getstate_setstate(tmp_path):
    out = _run_el(
        """
import copy

class SC:
    def __init__(x):
        self.x = x
    def __getstate__():
        return {"x": self.x + 100}
    def __setstate__(state):
        self.x = state["x"]

c = copy.copy(SC(1))
print(c.x)
""",
        tmp_path,
    )
    assert out.strip() == "101"


def test_copy_without_getstate_still_works(tmp_path):
    out = _run_el(
        """
import copy

class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
c = copy.copy(p)
d = copy.deepcopy(p)
print(c.x, c.y, d.x, d.y)
""",
        tmp_path,
    )
    assert out.strip() == "1 2 1 2"
