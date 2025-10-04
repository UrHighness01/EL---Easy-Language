import json
import sys
import subprocess
import os
from pathlib import Path

# Note: these CLI tests use the same Python environment and run the module entry directly.


def run_cli(args, input_text=None):
    python = sys.executable
    cmd = [python, '-m', 'el.cli'] + args
    env = os.environ.copy()
    # Ensure CWD is repo root when tests run
    cwd = Path(__file__).resolve().parents[1]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE if input_text is not None else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd)
    out, err = proc.communicate(input=input_text.encode('utf-8') if input_text is not None else None, timeout=10)
    return proc.returncode, out.decode('utf-8'), err.decode('utf-8')


def test_lint_list_rules_json():
    code, out, err = run_cli(['lint', '--format=json', '--list-rules'])
    assert code == 0
    data = json.loads(out)
    assert isinstance(data, list)
    assert any(item.get('code') == 'L1001' for item in data)


def test_fmt_stdin_stdout():
    src = '\tprint(1)\n'  # leading tab should become 4 spaces
    code, out, err = run_cli(['fmt', '-'], input_text=src)
    assert code == 0
    assert out.startswith('    ')
    assert out.endswith('\n')


def test_fmt_stdin_flag_alias():
    src = '\tprint(2)\n'
    code, out, err = run_cli(['fmt', '--stdin', '-'], input_text=src)
    assert code == 0
    assert out.startswith('    ')
    assert out.endswith('\n')


def test_fmt_diff_mode(tmp_path: Path):
    p = tmp_path / "x.el"
    p.write_text("\tprint(3)\n", encoding="utf-8")
    code, out, err = run_cli(['fmt', '--diff', str(p)])
    assert code == 0
    # Unified diff header expected
    assert out.startswith('--- ')
    assert '+++ ' in out


def test_cli_config_override(tmp_path: Path):
    # Create a custom config with a different tab width and ensure formatter respects it
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[fmt]\n tab_width = 2\n ensure_final_newline = true\n', encoding='utf-8')
    p = tmp_path / 'y.el'
    p.write_text('\tprint(4)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'fmt', str(p)])
    assert code == 0
    # 1 tab -> 2 spaces if config applied; in non-write mode prints header and content
    assert '\n+++' in out
    assert '  print(4)' in out


def test_lint_color_default_from_config(tmp_path: Path):
    # Create a temp config with lint.color=always and a small .el to lint
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n color = "always"\n', encoding='utf-8')
    f = tmp_path / 'z.el'
    f.write_text('print(x)\n', encoding='utf-8')  # triggers L1001 undefined name
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    assert code == 1
    # Expect ANSI color code for red (error) in text output
    assert '\x1b[31m' in out


def test_lint_color_flag_overrides_config(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n color = "always"\n', encoding='utf-8')
    f = tmp_path / 'w.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', '--color=never', str(f)])
    assert code == 1
    assert '\x1b[31m' not in out


def test_lint_summary_defaults_from_config(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n summary = true\n', encoding='utf-8')
    f = tmp_path / 'a.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    assert code == 1
    assert 'Summary:' in out


def test_lint_summary_only_default_from_config(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n summary_only = true\n', encoding='utf-8')
    f = tmp_path / 'b.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    assert code == 1
    # Should only include a summary line (no detailed diagnostics)
    lines = [ln for ln in out.splitlines() if ln.strip()]
    assert len(lines) == 1 and lines[0].startswith('Summary:')


def test_lint_summary_colored_when_color_always(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n color = "always"\n summary = true\n', encoding='utf-8')
    f = tmp_path / 'c.el'
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    assert code == 1
    # Red and yellow should appear in the summary counts
    assert '\x1b[31m' in out and '\x1b[33m' in out


def test_lint_fix_defaults_from_config(tmp_path: Path):
    # Configure lint.fix=true and verify it applies without passing --fix
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n fix = true\n', encoding='utf-8')
    f = tmp_path / 'fixit.el'
    f.write_text('if a == true:\n    return 1\nelse:\n    return 2\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    # Run may still have issues; ensure file was modified by default fix
    assert code in (0, 1)
    txt = f.read_text(encoding='utf-8')
    assert '== true' not in txt and 'else:' not in txt


def test_lint_fix_rules_defaults_from_config(tmp_path: Path):
    # Configure only a specific fix rule via list form
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n fix = true\n fix_rules = ["L3020"]\n', encoding='utf-8')
    f = tmp_path / 'fixsel.el'
    f.write_text('if a == true:\n    return 1\nelse:\n    return 2\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', str(f)])
    assert code in (0, 1)
    txt = f.read_text(encoding='utf-8')
    # Only comparison removed; else remains because L3021 not enabled
    assert '== true' not in txt
    assert 'else:' in txt


def test_lint_fix_flag_overrides_config(tmp_path: Path):
    # If config enables fix but CLI disables it, CLI takes precedence
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n fix = true\n', encoding='utf-8')
    f = tmp_path / 'noauto.el'
    f.write_text('if a == true:\n    return 1\nelse:\n    return 2\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', '--fix-diff', str(f)])
    # --fix-diff previews but does not write; file should remain untouched
    assert code in (0, 1)
    txt = f.read_text(encoding='utf-8')
    assert 'if a == true:' in txt and 'else:' in txt


def test_lint_jobs_flag_overrides_config(tmp_path: Path):
    # Configure jobs=1, then pass --jobs=2 to ensure flag is accepted and takes precedence
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\n jobs = 1\n summary = true\n', encoding='utf-8')
    f = tmp_path / 'jobs.el'
    # Simple file with one error to exercise linting path
    f.write_text('print(x)\n', encoding='utf-8')
    code, out, err = run_cli(['--config', str(cfg), 'lint', '--jobs=2', str(f)])
    # Exit non-zero due to error; summary should be present from config
    assert code == 1
    assert 'Summary:' in out
