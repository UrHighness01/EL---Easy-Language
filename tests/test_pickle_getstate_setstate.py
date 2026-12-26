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


def test_pickle_honors_getstate_and_setstate(tmp_path):
    out = _run_el(
        """
import pickle

class StateCustom:
    def __init__(x):
        self.x = x
    def __getstate__():
        return {"x": self.x * 2}
    def __setstate__(state):
        self.x = state["x"]

sc = StateCustom(3)
data = pickle.dumps(sc)
sc2 = pickle.loads(data)
print(sc2.x)
""",
        tmp_path,
    )
    assert out.strip() == "6"


def test_pickle_without_getstate_setstate_still_roundtrips(tmp_path):
    out = _run_el(
        """
import pickle

class Point:
    def __init__(x, y):
        self.x = x
        self.y = y

p = Point(1, 2)
p2 = pickle.loads(pickle.dumps(p))
print(p2.x, p2.y)
""",
        tmp_path,
    )
    assert out.strip() == "1 2"
