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


def test_plain_except_catches_exceptiongroup(tmp_path):
    out = _run_el(
        """
try:
    raise ExceptionGroup("multi", [ValueError("a")])
except Exception as eg:
    print("caught", eg)
""",
        tmp_path,
    )
    assert out.strip() == "caught multi (1 sub-exception)"


def test_exceptiongroup_split(tmp_path):
    out = _run_el(
        """
try:
    raise ExceptionGroup("multi", [ValueError("a"), TypeError("b"), KeyError("c")])
except Exception as eg:
    matched, rest = eg.split(ValueError)
    print(matched)
    print(rest)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == [
        "multi (1 sub-exception)",
        "multi (2 sub-exceptions)",
    ]


def test_exceptiongroup_subgroup(tmp_path):
    out = _run_el(
        """
try:
    raise ExceptionGroup("multi", [ValueError("a"), TypeError("b"), KeyError("c")])
except Exception as eg:
    sub = eg.subgroup(TypeError)
    print(sub)
    none_sub = eg.subgroup(OSError)
    print(none_sub)
""",
        tmp_path,
    )
    assert out.strip().splitlines() == [
        "multi (1 sub-exception)",
        "None",
    ]
