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


def test_fstring_set_literal_with_leading_space(tmp_path):
    out = _run_el('print(f"{ {1,2,3} }")\n', tmp_path)
    assert out.strip() == "{1, 2, 3}"


def test_fstring_dict_literal_with_leading_space(tmp_path):
    out = _run_el('print(f"{ {1: 2} }")\n', tmp_path)
    assert out.strip() == "{1: 2}"


def test_fstring_set_literal_with_extra_spaces(tmp_path):
    out = _run_el('print(f"{  {1,2}  }")\n', tmp_path)
    assert out.strip() == "{1, 2}"


def test_fstring_escaped_braces_still_work(tmp_path):
    out = _run_el('print(f"{{1,2}}")\n', tmp_path)
    assert out.strip() == "{1,2}"


def test_fstring_set_comprehension_with_leading_space(tmp_path):
    out = _run_el('print(f"{ {x for x in range(3)} }")\n', tmp_path)
    assert out.strip() == "{0, 1, 2}"
