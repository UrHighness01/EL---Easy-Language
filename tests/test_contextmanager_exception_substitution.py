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


def test_contextmanager_converts_exception_type(tmp_path):
    out = _run_el(
        """
from contextlib import contextmanager

@contextmanager
def ctx():
    try:
        yield 42
    except ValueError:
        raise RuntimeError("converted")

try:
    with ctx() as v:
        raise ValueError("oops")
except RuntimeError as e:
    print("outer caught:", e)
""",
        tmp_path,
    )
    assert out.strip() == "outer caught: converted"


def test_contextmanager_still_propagates_unhandled_exception(tmp_path):
    out = _run_el(
        """
from contextlib import contextmanager

@contextmanager
def ctx():
    try:
        yield 1
    finally:
        print("cleanup")

try:
    with ctx():
        raise ValueError("boom")
except ValueError as e:
    print("caught original:", e)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["cleanup", "caught original: boom"]


def test_contextmanager_still_suppresses_when_swallowed(tmp_path):
    out = _run_el(
        """
from contextlib import contextmanager

@contextmanager
def ctx():
    try:
        yield 1
    except ValueError:
        pass

with ctx():
    raise ValueError("suppressed")
print("after")
""",
        tmp_path,
    )
    assert out.strip() == "after"
