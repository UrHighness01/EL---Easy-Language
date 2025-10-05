from __future__ import annotations

from pathlib import Path
import json
import sys


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


def test_cache_clean_flag_json(tmp_path: Path):
    # Create cache dir and ensure it's removed by --cache-clean in JSON mode
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    # create a dummy file
    (cache_dir / 'dummy.py39.0.0.0.elc').write_text('{}\nX', encoding='utf-8')

    code, out, err = _run_cli(['cache', '--cache-clean', '--format', 'json', str(tmp_path)])
    assert code == 0, err
    data = json.loads(out)
    assert data['action'] == 'cache.clean'
    # Directory should be removed after clean
    assert not cache_dir.exists()
