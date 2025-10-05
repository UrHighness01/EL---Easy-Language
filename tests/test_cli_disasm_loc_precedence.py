import sys
import subprocess
from pathlib import Path


def run_cli(args, input_text=None, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE if input_text is not None else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=cwd,
    )
    out, err = proc.communicate(input=input_text.encode('utf-8') if input_text is not None else None, timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_disasm_loc_hidden_by_config_default(tmp_path: Path):
    # Prepare a small program and a config that hides @loc in disassembly
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\nloc = false\n', encoding='utf-8')
    prog = tmp_path / 'm.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', '--disasm', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Expect no @loc markers in disassembly output
    assert '@(' not in out and '@[' not in out and '@' not in out


def test_disasm_loc_cli_overrides_config_show(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\nloc = false\n', encoding='utf-8')
    prog = tmp_path / 'n.el'
    prog.write_text('i = 0\nwhile i < 2:\n  i = i + 1\nreturn i\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', '--disasm', '--disasm-loc=show', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Expect at least one @loc marker present when CLI overrides to show
    assert '@(' in out or '@[' in out or ' @' in out


def test_disasm_no_color_overrides_color_flag(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\nlegend = false\n', encoding='utf-8')
    prog = tmp_path / 'c.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    code, out, err = run_cli([
        '--config', str(cfg), 'run', '--engine', 'vm', '--disasm', '--disasm-color', '--disasm-no-color', str(prog)
    ], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Ensure no ANSI color codes present
    assert '\x1b[' not in out
