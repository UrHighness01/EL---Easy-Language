from __future__ import annotations

from pathlib import Path
import sys
import subprocess


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def test_conditional_breakpoint_and_print(tmp_path: Path):
    src = """
for i in range(5):
  print(i)
""".strip() + "\n"
    f = tmp_path / 'prog.el'
    f.write_text(src, encoding='utf-8')

    # Break only when i>2 and print i, then continue
    code, out, err = _run_cli([
        'run', '--debug', '--break', f":2?i>2", '--debug-commands', 'p i; c; c', str(f)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    # Program output
    assert out.replace('\r\n', '\n') == "0\n1\n2\n3\n4\n"
    # Debug stderr should include the printed value when paused (i == 3 first time)
    assert 'DBG' in err or '[DBG]' in err
    # We should see the printed value of i at the conditional break (first time i == 3)
    assert '3' in err

