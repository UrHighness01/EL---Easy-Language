from __future__ import annotations

from pathlib import Path
import json
import sys


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


def test_cache_prune_json_includes_name_based_reason(tmp_path: Path):
    # Create __elcache__ with one current and one name-based stale file (mismatch from filename)
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    from el.cli import VERSION as _EL_VER
    py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"

    # Current file (should stay)
    cur = cache_dir / f"main.{py_tag}.{_EL_VER}.elbc"
    cur.write_bytes(b"{}\nPAYLOAD")

    # Name-based stale file: wrong py tag in filename; invalid header to force name-based detection
    stale_name = cache_dir / f"util.py00.{_EL_VER}.elbc"
    stale_name.write_bytes(b"not-json\nOLD")  # header won't parse => by=name

    code, out, err = _run_cli(['cache', '--cache-prune', '--format', 'json', str(tmp_path)])
    assert code == 0, err
    data = json.loads(out)
    assert data['action'] == 'cache.prune'
    # Ensure stale file reported and includes details
    pruned = set(map(Path, data.get('pruned_files', [])))
    assert stale_name in pruned
    details = {Path(d['path']): d for d in data.get('pruned_details', [])}
    assert stale_name in details
    det = details[stale_name]
    assert det['by'] == 'name'
    assert det['expected'] == {'py': py_tag, 'el': _EL_VER}
    assert det['found']['py'] == 'py00'
    assert det['found']['el'] == _EL_VER
    # Current should remain
    assert cur.exists()


def test_cache_prune_json_includes_header_based_reason_and_dry_run(tmp_path: Path):
    # Create __elcache__ with a header-mismatched file; use dry-run to avoid deletion
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    from el.cli import VERSION as _EL_VER
    py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"

    hdr_bad = json.dumps({"el_version": "0.0.0", "py_version": "py00"}).encode('utf-8') + b"\nPAYLOAD"
    stale_hdr = cache_dir / f"mod.{py_tag}.{_EL_VER}.elbc"  # filename matches, but header mismatches
    stale_hdr.write_bytes(hdr_bad)

    code, out, err = _run_cli(['cache', '--cache-prune', '--cache-dry-run', '--format', 'json', str(tmp_path)])
    assert code == 0, err
    data = json.loads(out)
    pruned = set(map(Path, data.get('pruned_files', [])))
    assert stale_hdr in pruned
    details = {Path(d['path']): d for d in data.get('pruned_details', [])}
    assert stale_hdr in details
    det = details[stale_hdr]
    assert det['by'] == 'header'
    assert det['expected'] == {'py': py_tag, 'el': _EL_VER}
    assert det['found'] == {'py': 'py00', 'el': '0.0.0'}
    # Dry-run: file should not be deleted
    assert stale_hdr.exists()


def test_cache_prune_json_counts_and_exts_filter(tmp_path: Path):
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    from el.cli import VERSION as _EL_VER
    py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"

    # Header-mismatch elbc
    bad_hdr = json.dumps({"el_version": "0.0.0", "py_version": "py00"}).encode('utf-8') + b"\nPAYLOAD"
    stale_hdr = cache_dir / f"a.{py_tag}.{_EL_VER}.elbc"
    stale_hdr.write_bytes(bad_hdr)

    # Name-mismatch elc
    stale_name = cache_dir / f"b.py00.{_EL_VER}.elc"
    stale_name.write_bytes(b"{}\nX")

    # Current files for each ext
    cur_bc = cache_dir / f"c.{py_tag}.{_EL_VER}.elbc"
    cur_bc.write_bytes(b"{}\nY")
    cur_c = cache_dir / f"d.{py_tag}.{_EL_VER}.elc"
    cur_c.write_bytes(b"{}\nZ")

    # Filter to only elc should prune only the name-mismatch and report counts accordingly
    code, out, err = _run_cli(['cache', '--cache-prune', '--format', 'json', '--cache-exts', 'elc', str(tmp_path)])
    assert code == 0, err
    data = json.loads(out)
    pruned = set(map(Path, data.get('pruned_files', [])))
    assert stale_name in pruned and stale_hdr not in pruned
    by = data.get('pruned_by', {})
    # Only name-based should be counted
    assert by.get('name') == 1 and by.get('header') == 0
    # Ensure current elc not pruned
    assert cur_c.exists() and cur_bc.exists()
