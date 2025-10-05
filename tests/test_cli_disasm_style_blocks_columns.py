import subprocess
import sys
from pathlib import Path


def run_cli(args, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_disasm_style_blocks_columns(tmp_path: Path):
    prog = tmp_path / 'p.el'
    prog.write_text('x = 0\nwhile x < 2:\n  x = x + 1\nreturn x\n', encoding='utf-8')
    code, out, err = run_cli(['run', '--engine', 'vm', '--disasm', '--disasm-style', 'blocks+columns', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Should render block headers and maintain column alignment for opcode/arg
    lines = out.splitlines()
    assert any(ln.strip().endswith(':') and ln.strip().startswith('L') for ln in lines)  # has blocks
    ins_lines = [ln for ln in lines if ln.startswith('  ') and ln.strip() and ln.strip()[0].isdigit()]
    def arg_col(ln: str) -> int:
        colon = ln.index(':')
        body = ln[colon+1:]
        for delim in [' ;', ' @']:
            if delim in body:
                body = body.split(delim, 1)[0]
        tokens = [t for t in body.strip().split() if t]
        for t in reversed(tokens):
            if t.isdigit():
                return ln.index(t, colon+1)
        return -1
    with_args = [ln for ln in ins_lines if arg_col(ln) != -1]
    assert len(with_args) >= 2
    c1 = arg_col(with_args[0])
    c2 = arg_col(with_args[1])
    assert c1 == c2
