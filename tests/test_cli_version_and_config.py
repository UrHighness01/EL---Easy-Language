from __future__ import annotations

from pathlib import Path
import json


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import sys, subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


essential_keys_version = {"action", "el_version", "python"}

essential_keys_config = {"action", "config_path", "config_exists", "config", "env", "args", "meta"}


def test_version_json_shape():
    code, out, err = _run_cli(['--version-json'])
    assert code == 0, err
    data = json.loads(out)
    assert data.get('action') == 'version'
    assert essential_keys_version.issubset(data.keys())
    assert isinstance(data['python'], dict) and 'tag' in data['python'] and 'version' in data['python']


def test_print_config_shape(tmp_path: Path):
    cfg = tmp_path / 'el.toml'
    cfg.write_text('[lint]\njobs=2\n', encoding='utf-8')
    code, out, err = _run_cli(['--config', str(cfg), '--print-config'])
    assert code == 0, err
    data = json.loads(out)
    assert data.get('action') == 'print-config'
    assert essential_keys_config.issubset(data.keys())
    assert data['config_path'].endswith('el.toml')
    assert data['config_exists'] is True
    assert isinstance(data['config'], dict)
    assert isinstance(data['env'], dict)
    assert isinstance(data['args'], list)
    assert isinstance(data['meta'], dict) and 'el_version' in data['meta'] and 'python' in data['meta']
