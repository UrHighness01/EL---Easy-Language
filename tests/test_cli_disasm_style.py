import subprocess
import sys
from pathlib import Path


def run_cli(args, cwd=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_disasm_style_columns_from_config(tmp_path: Path):
    # Configure style preset to columns and ensure output shows aligned arg columns
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[disasm]\nstyle = "columns"\n', encoding='utf-8')
    prog = tmp_path / 'p.el'
    prog.write_text('a = 1\nb = 2\nreturn a\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'run', '--engine', 'vm', '--disasm', str(prog)], cwd=Path(__file__).resolve().parents[1])
    assert code == 0
    # Pick two lines with args and ensure arg starts at same column (alignment)
    ins_lines = [ln for ln in out.splitlines() if ln and ln[0].isdigit() and ':' in ln]
    def extract_arg_token_segment(ln: str):  # -> tuple[int, str] | tuple[int, None]
        # Extract segment between ':' and the first occurrence of ' ;' (comment) or ' @' (loc)
        colon = ln.index(':')
        body = ln[colon+1:]
        # delimiters that may appear after arg
        for delim in [' ;', ' @']:
            if delim in body:
                body = body.split(delim, 1)[0]
        tokens = [t for t in body.strip().split() if t]
        if not tokens:
            return (-1, None)
        last = tokens[-1]
        if last.isdigit():
            # Find absolute index of this token
            start = ln.index(last, colon+1)
            return (start, last)
        return (-1, None)
    with_args = []
    for ln in ins_lines:
        pos, tok = extract_arg_token_segment(ln)
        if pos != -1:
            with_args.append((ln, pos))
    # Require at least two lines with args to compare
    assert len(with_args) >= 2
    def arg_col(ln_with_pos) -> int:
        return ln_with_pos[1]
    c1 = arg_col(with_args[0])
    c2 = arg_col(with_args[1])
    assert c1 != -1 and c2 != -1
    assert c1 == c2


def test_disasm_style_blocks_flag_overridden(tmp_path: Path):
    # Using blocks style should introduce a block header L0:
    prog = tmp_path / 'q.el'
    prog.write_text('x = 1\nreturn x\n', encoding='utf-8')
    repo_root = Path(__file__).resolve().parents[1]
    # Enable blocks via CLI
    code, out, err = run_cli(['run', '--engine', 'vm', '--disasm', '--disasm-style', 'blocks', str(prog)], cwd=repo_root)
    assert code == 0
    assert any(ln.strip().startswith('L0:') for ln in out.splitlines())
    # Override to disable blocks explicitly
    code, out, err = run_cli(['run', '--engine', 'vm', '--disasm', '--disasm-style', 'blocks', '--disasm-no-blocks', str(prog)], cwd=repo_root)
    assert code == 0
    assert not any(ln.strip().startswith('L0:') for ln in out.splitlines())
