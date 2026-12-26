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


def test_loads_decodes_unicode_escape(tmp_path):
    out = _run_el('import json\nprint(json.loads("\\"\\\\u00e9\\""))\n', tmp_path)
    assert out.strip() == "é"


def test_loads_decodes_surrogate_pair(tmp_path):
    out = _run_el('import json\nprint(json.loads("\\"\\\\ud83d\\\\ude00\\""))\n', tmp_path)
    assert out.strip() == "\U0001F600"


def test_roundtrip_unicode_through_dumps_and_loads(tmp_path):
    out = _run_el(
        'import json\n'
        's = "café \U0001F600"\n'
        'print(json.loads(json.dumps(s)) == s)\n',
        tmp_path,
    )
    assert out.strip() == "True"
