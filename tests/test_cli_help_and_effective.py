from __future__ import annotations

from pathlib import Path
import json


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import sys, subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


def test_help_alias_forms_exit_zero():
    for args in (['help', 'run'], ['run', '--help'], ['help', 'fmt'], ['fmt', '--help'], ['help', 'lint'], ['lint', '--help'], ['help', 'cache'], ['cache', '--help']):
        code, out, err = _run_cli(args)
        assert code == 0
        assert out or err  # depending on platform help may print to stdout


def test_print_config_effective_shape(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[cache]\ndisable = true\n[lint]\nfail_on = "warning"\n', encoding='utf-8')
    # CLI overrides lint color; env overrides AST cache
    import os
    env = os.environ.copy()
    env['EL_DISABLE_AST_CACHE'] = '1'
    import sys, subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli', '--config', str(cfg), '--print-config-effective', '--color', 'always'], capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1], env=env)
    assert proc.returncode == 0, proc.stderr
    data = json.loads(proc.stdout)
    assert data.get('action') == 'print-config-effective'
    assert isinstance(data['cache'], dict)
    # env disables AST cache => ast_cache_enabled False; config disable true would also disable if env absent
    assert data['cache']['ast_cache_enabled'] is False
    # bc cache: default from config (disable not set) => enabled unless disabled elsewhere
    assert 'bc_cache_enabled' in data['cache']
    assert data['lint']['fail_on'] == 'warning'
    assert data['lint']['color'] == 'always'
