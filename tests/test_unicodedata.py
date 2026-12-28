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


def test_unicodedata_explicit_null_default_is_honored(tmp_path):
    """Regression: name/numeric/decimal/digit treated an explicitly-passed
    default=null as "no default given" and raised ValueError instead of
    returning None, unlike CPython's unicodedata.name(char, None) -> None."""
    out = _run_el(
        """
import unicodedata

print(unicodedata.name(chr(0x10FFFF), null) is null)
print(unicodedata.numeric("A", null) is null)
print(unicodedata.decimal("A", null) is null)
print(unicodedata.digit("A", null) is null)
print(unicodedata.name("A", null))
print(unicodedata.numeric("5", null))
print(unicodedata.name(chr(0x10FFFF), "fallback"))
try:
    unicodedata.name(chr(0x10FFFF))
    print("no error")
except ValueError:
    print("ValueError")
""",
        tmp_path,
    )
    assert out.strip().splitlines() == [
        "True",
        "True",
        "True",
        "True",
        "LATIN CAPITAL LETTER A",
        "5.0",
        "fallback",
        "ValueError",
    ]
