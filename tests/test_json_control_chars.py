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


def test_dumps_escapes_control_characters(tmp_path):
    out = _run_el('import json\nprint(json.dumps("\\u0001"))\n', tmp_path)
    assert out.strip() == '"\\u0001"'


def test_loads_rejects_unescaped_control_character(tmp_path):
    out = _run_el(
        'import json\n'
        'try:\n'
        '    json.loads("\\"a\\tb\\"")\n'
        'except ValueError:\n'
        '    print("rejected")\n'
        'else:\n'
        '    print("accepted")\n',
        tmp_path,
    )
    assert out.strip() == "rejected"


def test_dumps_loads_control_char_roundtrip(tmp_path):
    out = _run_el(
        'import json\n'
        's = "\\u0001"\n'
        'print(json.loads(json.dumps(s)) == s)\n',
        tmp_path,
    )
    assert out.strip() == "True"
