import os
import subprocess
import sys

import pytest

_needs_taskgroup = pytest.mark.skipif(sys.version_info < (3, 11), reason="asyncio.TaskGroup needs Python 3.11+")


def _run_el(code, tmp_path, expect_success=True):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    if expect_success:
        assert result.returncode == 0, result.stderr
    return result


@_needs_taskgroup
def test_except_star_catches_taskgroup_exception_async(tmp_path):
    result = _run_el(
        """
import asyncio

async def main():
    try:
        async with asyncio.TaskGroup() as tg:
            async def fail():
                raise ValueError("task failed")
            tg.create_task(fail())
    except* ValueError as eg:
        print("caught", len(eg.exceptions))

asyncio.run(main())
""",
        tmp_path,
    )
    assert result.stdout.strip() == "caught 1"


@_needs_taskgroup
def test_except_star_lets_unmatched_taskgroup_exception_propagate(tmp_path):
    result = _run_el(
        """
import asyncio

async def main():
    try:
        async with asyncio.TaskGroup() as tg:
            async def fail():
                raise KeyError("missing")
            tg.create_task(fail())
    except* ValueError:
        print("should not reach here")

asyncio.run(main())
""",
        tmp_path,
        expect_success=False,
    )
    assert result.returncode != 0
    assert "should not reach here" not in result.stdout


def test_except_star_still_works_for_el_raised_exception_group(tmp_path):
    result = _run_el(
        """
try:
    raise ExceptionGroup("multi", [ValueError("a"), TypeError("b")])
except* ValueError as eg:
    print("value errors:", len(eg.exceptions))
except* TypeError as eg:
    print("type errors:", len(eg.exceptions))
""",
        tmp_path,
    )
    assert result.stdout.strip().splitlines() == ["value errors: 1", "type errors: 1"]
