import os
import subprocess
import sys


def _run_el(code, tmp_path, pure=True):
    script = tmp_path / "probe.el"
    script.write_text(code)
    env = dict(os.environ)
    if pure:
        env["EL_PURE_STDLIB"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "el.cli", "run", str(script)],
        capture_output=True, text=True, env=env, cwd=os.path.dirname(os.path.dirname(__file__)),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_dumps_non_string_keys_are_stringified(tmp_path):
    out = _run_el('import json\nprint(json.dumps({1: "a", 2: "b"}))\n', tmp_path)
    assert out.strip() == '{"1": "a", "2": "b"}'


def test_dumps_non_string_keys_indented(tmp_path):
    out = _run_el('import json\nprint(json.dumps({1: "a"}, indent=2))\n', tmp_path)
    assert '"1"' in out


def test_dumps_nan_and_infinity(tmp_path):
    out = _run_el(
        'import json\n'
        'print(json.dumps(float("nan")))\n'
        'print(json.dumps(float("inf")))\n'
        'print(json.dumps(float("-inf")))\n',
        tmp_path,
    )
    assert out.strip().splitlines() == ["NaN", "Infinity", "-Infinity"]


def test_loads_nan_and_infinity(tmp_path):
    out = _run_el(
        'import json\n'
        'print(json.loads("NaN"))\n'
        'print(json.loads("Infinity"))\n'
        'print(json.loads("-Infinity"))\n',
        tmp_path,
    )
    assert out.strip().splitlines() == ["nan", "inf", "-inf"]


def test_dumps_ensure_ascii_default_true(tmp_path):
    out = _run_el('import json\nprint(json.dumps("h\\u00e9llo"))\n', tmp_path)
    assert out.strip() == '"h\\u00e9llo"'


def test_dumps_ensure_ascii_false(tmp_path):
    out = _run_el('import json\nprint(json.dumps("h\\u00e9llo", ensure_ascii=false))\n', tmp_path)
    assert out.strip() == '"h\xe9llo"'


def test_dumps_ensure_ascii_astral_surrogate_pair(tmp_path):
    out = _run_el('import json\nprint(json.dumps("\U0001F600"))\n', tmp_path)
    assert out.strip() == '"\\ud83d\\ude00"'


def test_loads_invalid_json_raises_catchable_error(tmp_path):
    out = _run_el(
        'import json\n'
        'try:\n'
        '    json.loads("{invalid")\n'
        'except ValueError as e:\n'
        '    print("caught")\n',
        tmp_path,
    )
    assert out.strip() == "caught"
