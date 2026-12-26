import os
import subprocess
import sys


def _run_el(code, tmp_path):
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


def test_datetime_timezone_class(tmp_path):
    out = _run_el(
        """
from datetime import timezone, timedelta, datetime

tz = timezone(timedelta(hours=5))
d = datetime(2024, 1, 1, 12, 0, tzinfo=tz)
print(d)
print(d.astimezone(timezone.utc))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == [
        "2024-01-01 12:00:00+05:00",
        "2024-01-01 07:00:00+00:00",
    ]


def test_time_module_strftime_gmtime(tmp_path):
    out = _run_el(
        """
import time

print(time.strftime("%Y", time.gmtime(0)))
""",
        tmp_path,
    )
    assert out.strip() == "1970"


def test_time_module_strptime_mktime(tmp_path):
    out = _run_el(
        """
import time

t = time.strptime("2024-03-01", "%Y-%m-%d")
print(t.tm_year, t.tm_mon, t.tm_mday)
""",
        tmp_path,
    )
    assert out.strip() == "2024 3 1"
