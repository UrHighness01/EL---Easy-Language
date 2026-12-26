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


def test_map_is_lazy_iterator_sharing_source(tmp_path):
    out = _run_el(
        """
it = iter([1, 2, 3, 4, 5])
m = map(lambda x: x * 2, it)
print(next(m))
print(list(it))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["2", "[2, 3, 4, 5]"]


def test_filter_is_lazy_iterator_sharing_source(tmp_path):
    out = _run_el(
        """
it = iter([1, 2, 3, 4, 5])
f = filter(lambda x: x > 2, it)
print(next(f))
print(list(it))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["3", "[4, 5]"]


def test_zip_is_lazy_iterator_sharing_sources(tmp_path):
    out = _run_el(
        """
it3 = iter([1, 2, 3])
it4 = iter([10, 20, 30])
z = zip(it3, it4)
print(next(z))
print(list(it3))
print(list(it4))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["(1, 10)", "[2, 3]", "[20, 30]"]


def test_zip_strict_still_raises_on_mismatch(tmp_path):
    out = _run_el(
        """
try:
    list(zip([1,2], [1,2,3], strict=true))
except ValueError:
    print("caught")
print(list(zip([1,2,3], [4,5,6], strict=true)))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["caught", "[(1, 4), (2, 5), (3, 6)]"]
