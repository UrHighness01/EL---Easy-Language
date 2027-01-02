import os
import subprocess
import sys


def _run_el(code, tmp_path, pure_stdlib=None):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    if pure_stdlib is None:
        env.pop("EL_PURE_STDLIB", None)
    else:
        env["EL_PURE_STDLIB"] = pure_stdlib
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


CODE = """
from collections import Counter

c1 = Counter(a=1, b=2)
c2 = Counter(b=3, c=4)
print(c1 | c2)
"""


def test_counter_union_operator_takes_max_not_sum(tmp_path):
    # Counter's `|` is a union that takes the max count per key - it must
    # not be confused with plain dict union (`{**a, **b}`-style overwrite)
    # or with Counter's own `+` (which sums counts): Counter subclasses
    # dict, so the interpreter's dict-union fast path for `|` previously
    # matched it too, routed through `dict.copy().update(...)`, and
    # Counter.update() ADDS counts instead of replacing them - silently
    # giving the same (wrong) result as `c1 + c2`.
    out = _run_el(CODE, tmp_path, pure_stdlib=None)
    assert out.strip() == "Counter({'c': 4, 'b': 3, 'a': 1})"


def test_counter_union_operator_pure_stdlib(tmp_path):
    out = _run_el(CODE, tmp_path, pure_stdlib="1")
    assert out.strip() == "Counter({'c': 4, 'b': 3, 'a': 1})"
