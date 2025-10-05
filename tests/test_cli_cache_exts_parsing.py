from __future__ import annotations

from pathlib import Path
import json
import sys


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


def test_cache_exts_whitespace_and_duplicates(tmp_path: Path):
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    from el.cli import VERSION as _EL_VER
    py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"

    # Name-mismatch elc (stale)
    stale_c = cache_dir / f"x.py00.{_EL_VER}.elc"
    stale_c.write_bytes(b"{}\nX")
    # Name-mismatch elbc (stale)
    stale_bc = cache_dir / f"y.py00.{_EL_VER}.elbc"
    stale_bc.write_bytes(b"{}\nY")

    # current files for each ext
    cur_c = cache_dir / f"c.{py_tag}.{_EL_VER}.elc"
    cur_c.write_bytes(b"{}\nZ")
    cur_bc = cache_dir / f"b.{py_tag}.{_EL_VER}.elbc"
    cur_bc.write_bytes(b"{}\nZ")

    # Provide mixed separators and duplicates; should parse into {elc, elbc}
    code, out, err = _run_cli(['cache', '--cache-prune', '--format', 'json', '--cache-exts', '  elc,  elbc  elc  ', str(tmp_path)])
    assert code == 0, err
    data = json.loads(out)
    pruned = set(map(Path, data.get('pruned_files', [])))
    # Both stale files should be pruned
    assert stale_c in pruned and stale_bc in pruned
    # Current ones should remain
    assert cur_c.exists() and cur_bc.exists()
