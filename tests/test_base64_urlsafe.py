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


def test_urlsafe_b64encode_swaps_unsafe_chars(tmp_path):
    out = _run_el(
        'import base64\n'
        'print(base64.urlsafe_b64encode(bytes([255, 254])))\n',
        tmp_path,
    )
    assert out.strip() == "__4="


def test_urlsafe_b64decode_roundtrip(tmp_path):
    out = _run_el(
        'import base64\n'
        'enc = base64.urlsafe_b64encode(bytes([255, 254, 253]))\n'
        'print(base64.urlsafe_b64decode(enc))\n',
        tmp_path,
    )
    assert out.strip() == "[255, 254, 253]"
