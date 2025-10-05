from __future__ import annotations

from pathlib import Path
import sys
import subprocess


def _run_cli(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=cwd)
    return proc.returncode, proc.stdout, proc.stderr


def test_debug_breakpoint_and_continue(tmp_path: Path):
    # Create a simple program
    src = """
print(1)
print(2)
""".strip() + "\n"
    f = tmp_path / 'prog.el'
    f.write_text(src, encoding='utf-8')

    code, out, err = _run_cli(['run', '--debug', '--break', f"{f}:{2}", '--debug-commands', 'c;c', str(f)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0, err
    assert out.replace('\r\n', '\n') == "1\n2\n"
    # Debugger should announce the pause
    assert '[DBG]' in err
