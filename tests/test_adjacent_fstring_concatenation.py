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


def test_two_adjacent_fstrings_on_one_line(tmp_path):
    out = _run_el('x = 5\nprint(f"{x}" f" and {x}")\n', tmp_path)
    assert out.strip() == "5 and 5"


def test_adjacent_fstrings_across_parenthesized_lines(tmp_path):
    out = _run_el(
        'x = 5\n'
        's2 = (\n'
        '    f"{x}"\n'
        '    f" and {x}"\n'
        ')\n'
        'print(s2)\n',
        tmp_path,
    )
    assert out.strip() == "5 and 5"


def test_mixed_plain_and_fstring_literals(tmp_path):
    out = _run_el(
        'x = 1\n'
        'print("a" f"{x}" "b")\n'
        'print(f"{x}" "literal" f"{x+1}")\n',
        tmp_path,
    )
    assert out.strip().splitlines() == ["a1b", "1literal2"]


def test_plain_adjacent_strings_still_concatenate(tmp_path):
    out = _run_el('print("only" "plain" "strings")\n', tmp_path)
    assert out.strip() == "onlyplainstrings"
