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


def test_counter_repr_sorts_by_count_descending(tmp_path):
    out = _run_el(
        """
from collections import Counter

c1 = Counter("abracadabra")
c2 = Counter("alabama")
print(c1 - c2)
""",
        tmp_path,
    )
    assert out.strip() == "Counter({'r': 2, 'a': 1, 'b': 1, 'c': 1, 'd': 1})"


def test_counter_repr_ties_keep_insertion_order(tmp_path):
    out = _run_el(
        """
from collections import Counter

print(Counter("abracadabra"))
""",
        tmp_path,
    )
    assert out.strip() == "Counter({'a': 5, 'b': 2, 'r': 2, 'c': 1, 'd': 1})"
