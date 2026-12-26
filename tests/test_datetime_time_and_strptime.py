import os
import subprocess
import sys


def _run_el(code, tmp_path):
    # These exercise el/stdlib/datetime.py (the real-Python FFI wrapper)
    # specifically, not the pure-EL overlay the test suite otherwise
    # defaults to (see tests/conftest.py), since the pure overlay's
    # datetime module is a different, lower-level date-math API.
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    env.pop("EL_PURE_STDLIB", None)
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_datetime_module_exports_time_class(tmp_path):
    out = _run_el(
        """
from datetime import time

t = time(14, 30, 0)
print(t)
""",
        tmp_path,
    )
    assert out.strip() == "14:30:00"


def test_datetime_strptime_classmethod(tmp_path):
    out = _run_el(
        """
from datetime import datetime

print(datetime.strptime("2024-03-01", "%Y-%m-%d"))
""",
        tmp_path,
    )
    assert out.strip() == "2024-03-01 00:00:00"


def test_date_fromisoformat_classmethod(tmp_path):
    out = _run_el(
        """
from datetime import date

print(date.fromisoformat("2024-03-01"))
""",
        tmp_path,
    )
    assert out.strip() == "2024-03-01"
