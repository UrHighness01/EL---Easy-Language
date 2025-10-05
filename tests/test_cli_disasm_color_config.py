import subprocess
import sys
from pathlib import Path


def run_cli(args, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_disasm_color_respects_config_never(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\ncolor = "never"\n', encoding='utf-8')
    prog = tmp_path / 'p.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', '--disasm', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    assert '\x1b[' not in out


def test_disasm_color_respects_config_always(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\ncolor = "always"\n', encoding='utf-8')
    prog = tmp_path / 'q.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', '--disasm', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Since tests capture stdout (non-TTY), 'always' should still force color
    assert '\x1b[' in out
