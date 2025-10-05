import json
import subprocess
import sys
from pathlib import Path


def run_cli(args, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_disasm_out_writes_file(tmp_path: Path):
    prog = tmp_path / 'a.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    out_file = tmp_path / 'dis.txt'
    code, out, err = run_cli(['run', '--engine', 'vm', '--disasm', '--disasm-out', str(out_file), str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    assert out_file.exists() and out_file.read_text(encoding='utf-8').strip() != ''

def test_disasm_out_fallback_stdout(tmp_path: Path):
    prog = tmp_path / 'c.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    bad_path = tmp_path / 'no' / 'such' / 'dir' / 'd.txt'
    code, out, err = run_cli(['run', '--engine', 'vm', '--disasm', '--disasm-out', str(bad_path), str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Should have printed disassembly to stdout due to fallback
    assert out.strip().startswith('0000:')


def test_profile_config_defaults(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    # enable profiling and JSON output with top=1 and export to speedscope (to stdout)
    cfg.write_text('[profile]\nenable = true\njson = true\ntop = 1\nexport = "speedscope"\n', encoding='utf-8')
    prog = tmp_path / 'b.el'
    prog.write_text('i = 0\nwhile i < 2:\n  i = i + 1\nreturn i\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Expect JSON profile in stdout
    assert '{' in out and '"total"' in out
