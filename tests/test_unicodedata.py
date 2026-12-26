import os
import subprocess
import sys


def _run_el(code, tmp_path):
    script = tmp_path / "probe.el"
    script.write_text(code)
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_unicodedata_name_and_category(tmp_path):
    out = _run_el(
        """
import unicodedata

print(unicodedata.name("A"))
print(unicodedata.category("5"))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["LATIN CAPITAL LETTER A", "Nd"]


def test_unicodedata_normalize_and_numeric(tmp_path):
    out = _run_el(
        """
import unicodedata

print(unicodedata.normalize("NFC", "e\\u0301"))
print(unicodedata.numeric("5"))
""",
        tmp_path,
    )
    assert out.strip().splitlines() == ["\u00e9", "5.0"]


def test_unicodedata_lookup(tmp_path):
    out = _run_el(
        """
import unicodedata

print(unicodedata.lookup("LATIN SMALL LETTER A"))
""",
        tmp_path,
    )
    assert out.strip() == "a"
