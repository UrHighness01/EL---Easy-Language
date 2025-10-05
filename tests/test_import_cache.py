from __future__ import annotations

from pathlib import Path
import time
import json

from el.interpreter import Interpreter


def test_ast_cache_created_and_used(tmp_path: Path):
    pkg = tmp_path / "m"
    pkg.mkdir()
    mod = pkg / "__init__.el"
    mod.write_text("x = 1\n", encoding="utf-8")
    interp = Interpreter()
    interp.module_search_path = [str(tmp_path)]
    m = interp.load_module("m")
    assert isinstance(m, dict) and m["x"] == 1
    # cache file should exist
    cache_dir = pkg / "__elcache__"
    assert cache_dir.exists()
    # there should be one .elc file
    files = [p for p in cache_dir.glob("*.elc")]
    assert files, "expected a cache file to be created"


def test_ast_cache_invalidates_on_change(tmp_path: Path):
    pkg = tmp_path / "m2"
    pkg.mkdir()
    mod = pkg / "__init__.el"
    mod.write_text("x = 1\n", encoding="utf-8")
    interp = Interpreter()
    interp.module_search_path = [str(tmp_path)]
    _ = interp.load_module("m2")
    cache_dir = pkg / "__elcache__"
    files = list(cache_dir.glob("*.elc"))
    assert files
    # Modify source; ensure mtime advances
    time.sleep(0.01)
    mod.write_text("x = 2\n", encoding="utf-8")
    interp2 = Interpreter()
    interp2.module_search_path = [str(tmp_path)]
    m2 = interp2.load_module("m2")
    assert m2["x"] == 2


def test_disable_cache_via_env(tmp_path: Path, monkeypatch):
    # Ensure no cache directory is created when disabled via env
    pkg = tmp_path / "mm"
    pkg.mkdir()
    mod = pkg / "__init__.el"
    mod.write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setenv('EL_DISABLE_AST_CACHE', '1')
    interp = Interpreter()
    interp.module_search_path = [str(tmp_path)]
    _ = interp.load_module("mm")
    cache_dir = pkg / "__elcache__"
    assert not cache_dir.exists()


def test_disable_cache_via_config(tmp_path: Path, monkeypatch):
    # When running through CLI with config [cache].disable=true, importing should not create cache
    pkg = tmp_path / "mc"
    pkg.mkdir()
    (pkg / "__init__.el").write_text("x = 1\n", encoding="utf-8")
    # Create a small program that imports mc
    prog = tmp_path / "main.el"
    prog.write_text("import mc\n", encoding="utf-8")
    # Write el.toml disabling cache
    (tmp_path / 'el.toml').write_text('[cache]\ndisable = true\n', encoding='utf-8')
    # Run via CLI to honor config
    import sys, subprocess, os
    python = sys.executable
    cmd = [python, '-m', 'el.cli', '--config', str(tmp_path / 'el.toml'), 'run', '--engine', 'interp', '-I', str(tmp_path), str(prog)]
    proc = subprocess.run(cmd, cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert not (pkg / "__elcache__").exists()


def _run_cli(args: list[str]) -> tuple[int, str, str]:
    import sys, subprocess
    proc = subprocess.run([sys.executable, '-m', 'el.cli'] + args, capture_output=True, text=True, cwd=Path(__file__).resolve().parents[1])
    return proc.returncode, proc.stdout, proc.stderr


def test_bc_cache_created_and_used(tmp_path: Path):
    # VM bytecode cache should be created next to the source when running via VM
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    code, out, err = _run_cli(['run', '--engine', 'vm', str(mod)])
    assert code == 0, err
    cache_dir = tmp_path / '__elcache__'
    assert cache_dir.exists()
    files = list(cache_dir.glob('*.elbc'))
    assert files, 'expected a .elbc bytecode cache file'


def test_bc_cache_invalidates_on_change(tmp_path: Path):
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    assert _run_cli(['run', '--engine', 'vm', str(mod)])[0] == 0
    files1 = list((tmp_path / '__elcache__').glob('*.elbc'))
    assert files1
    # Change source to bump mtime/size
    import time as _t
    _t.sleep(0.01)
    mod.write_text('x = 2\n', encoding='utf-8')
    assert _run_cli(['run', '--engine', 'vm', str(mod)])[0] == 0
    files2 = list((tmp_path / '__elcache__').glob('*.elbc'))
    assert files2  # should exist; content updated, but file name stable


def test_disable_bc_cache_via_env(tmp_path: Path, monkeypatch):
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    monkeypatch.setenv('EL_DISABLE_BC_CACHE', '1')
    code, out, err = _run_cli(['run', '--engine', 'vm', str(mod)])
    assert code == 0, err
    assert not (tmp_path / '__elcache__').exists()


def test_disable_bc_cache_via_config(tmp_path: Path):
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    (tmp_path / 'el.toml').write_text('[cache]\nbc_disable = true\n', encoding='utf-8')
    code, out, err = _run_cli(['--config', str(tmp_path/'el.toml'), 'run', '--engine', 'vm', str(mod)])
    assert code == 0, err
    assert not (tmp_path / '__elcache__').exists()


def test_enable_bc_cache_via_cli_over_config(tmp_path: Path):
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    (tmp_path / 'el.toml').write_text('[cache]\nbc_disable = true\n', encoding='utf-8')
    code, out, err = _run_cli(['--config', str(tmp_path/'el.toml'), 'run', '--engine', 'vm', '--bc-cache', str(mod)])
    assert code == 0, err
    assert (tmp_path / '__elcache__').exists()


def test_cache_clean_command_removes_cache(tmp_path: Path):
    # Create a cache by running VM, then clean it
    mod = tmp_path / 'main.el'
    mod.write_text('x = 1\n', encoding='utf-8')
    code, out, err = _run_cli(['run', '--engine', 'vm', str(mod)])
    assert code == 0, err
    cache_dir = tmp_path / '__elcache__'
    assert cache_dir.exists()
    # Clean via CLI with the target tmp_path
    code, out, err = _run_cli(['cache', str(tmp_path)])
    assert code == 0, err
    assert not cache_dir.exists()


def test_cache_prune_removes_only_stale_files(tmp_path: Path):
    # Create a __elcache__ dir and place one current-version file and one stale file
    cache_dir = tmp_path / '__elcache__'
    cache_dir.mkdir()
    import sys as _sys
    from el.cli import VERSION as _EL_VER
    py_tag = f"py{_sys.version_info.major}{_sys.version_info.minor}"
    # Current file (should stay)
    cur = cache_dir / f"main.{py_tag}.{_EL_VER}.elbc"
    cur.write_bytes(b"{}\nPAYLOAD")
    # Stale file (different py tag) should be pruned
    stale = cache_dir / f"main.py00.{_EL_VER}.elbc"
    stale.write_bytes(b"{}\nOLD")
    # Another stale file (different EL version)
    stale2 = cache_dir / f"main.{py_tag}.0.0.0.elc"
    stale2.write_bytes(b"{}\nOLD2")
    assert cur.exists() and stale.exists() and stale2.exists()
    code, out, err = _run_cli(['cache', '--cache-prune', str(tmp_path)])
    assert code == 0, err
    # Directory should remain, stale files removed, current remains
    assert cache_dir.exists()
    assert cur.exists()
    assert not stale.exists()
    assert not stale2.exists()
