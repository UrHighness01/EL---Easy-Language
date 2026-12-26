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


def test_pickle_honors_reduce(tmp_path):
    out = _run_el(
        """
import pickle

class Custom:
    def __init__(x):
        self.x = x
    def __reduce__():
        return (Custom, (self.x * 10,))

c = Custom(3)
c2 = pickle.loads(pickle.dumps(c))
print(c2.x)
""",
        tmp_path,
    )
    assert out.strip() == "30"
