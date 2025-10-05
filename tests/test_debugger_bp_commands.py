from __future__ import annotations

from pathlib import Path
import sys
import subprocess


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def test_dynamic_breakpoint_add_and_delete(tmp_path: Path):
    src = """
for i in range(5):
  print(i)
""".strip() + "\n"
    f = tmp_path / 'prog.el'
    f.write_text(src, encoding='utf-8')

    # Add a conditional breakpoint dynamically, print i when paused, then delete it and continue
    code, out, err = _run_cli([
        'run', '--debug', '--debug-commands', 'b :2?i>2; p i; bd 1; c', str(f)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    # Program output is printed to stdout
    assert out.replace('\r\n', '\n') == "0\n1\n2\n3\n4\n"
    # We should have paused once and printed 3 in the debugger output
    err_nl = err.replace('\r\n', '\n')
    assert err_nl.count('[DBG]') == 1
    assert '\n3\n' in err_nl or ' 3' in err_nl
