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


def test_islice_leaves_remaining_items_on_shared_iterator(tmp_path):
    out = _run_el(
        """
from itertools import islice

it = iter([1, 2, 3])
print(list(islice(it, 2)))
print(list(it))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["[1, 2]", "[3]"]


def test_islice_with_step_leaves_remaining_items(tmp_path):
    out = _run_el(
        """
from itertools import islice

it = iter(range(10))
print(list(islice(it, 0, 4, 2)))
print(list(it))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["[0, 2]", "[4, 5, 6, 7, 8, 9]"]
