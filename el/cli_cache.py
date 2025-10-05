from __future__ import annotations

from pathlib import Path
import sys
from typing import Any, Iterable


def handle_cache(ns: Any, version: str) -> None:
    """Handle 'el cache' operations: status, clean, prune with dry-run/JSON.

    Args:
      ns: argparse.Namespace with parsed flags and paths
      version: EL version string for staleness checks
    """
    import shutil
    import json as _json

    targets: list[Path] = []
    # Compat: if user provided a single positional after 'cache', argparse captured it as 'file'
    if (not getattr(ns, 'paths', None)) and getattr(ns, 'file', None):
        ns.paths = [ns.file]
    if getattr(ns, 'paths', None):
        for spec in ns.paths:
            p = Path(spec)
            targets.append(p)
    else:
        targets.append(Path.cwd())

    def _find_cache_dirs(base: Path) -> Iterable[Path]:
        try:
            if base.is_file():
                d = base.parent / "__elcache__"
                if d.exists() and d.is_dir():
                    yield d
                return
            d0 = base / "__elcache__"
            if d0.exists() and d0.is_dir():
                yield d0
            for d in base.rglob("__elcache__"):
                try:
                    if d.exists() and d.is_dir():
                        yield d
                except Exception:
                    continue
        except Exception:
            return

    # Status mode: list cache directories with counts/sizes
    if getattr(ns, 'cache_status', False):
        entries = []
        seen: set[str] = set()
        total_files = 0
        for t in targets:
            for d in _find_cache_dirs(t):
                key = str(d.resolve()) if d.exists() else str(d)
                if key in seen:
                    continue
                seen.add(key)
                file_count = 0
                bytes_sum = 0
                try:
                    for p in d.rglob('*'):
                        if p.is_file():
                            file_count += 1
                            try:
                                bytes_sum += p.stat().st_size
                            except Exception:
                                pass
                except Exception:
                    pass
                entries.append({"dir": key, "files": file_count, "bytes": bytes_sum})
                total_files += file_count
        dirs_count = len(entries)
        if ns.format == 'json':
            print(_json.dumps({
                "action": "cache.status",
                "targets": [str(x) for x in targets],
                "dirs": entries,
                "summary": {"dirs": dirs_count, "files": total_files, "bytes": sum(e.get('bytes', 0) for e in entries)},
            }, ensure_ascii=False))
        else:
            if not entries:
                print("No __elcache__ directories found")
            else:
                print(f"Found {len(entries)} cache directorie(s):")
                for e in entries:
                    sz = e.get('bytes', 0)
                    print(f" - {e.get('dir')}  ({e.get('files', 0)} file(s), {sz} bytes)")
                print(f"Total: {dirs_count} directorie(s), {total_files} file(s), {sum(e.get('bytes', 0) for e in entries)} bytes")
        return

    removed_dirs: list[str] = []
    removed_files = 0
    failed: list[str] = []
    seen: set[str] = set()
    # Prune criteria: keep files matching current EL VERSION and current Python minor tag
    cur_py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
    cur_el_ver = version
    pruned_files: list[str] = []
    pruned_details: list[dict[str, object]] = []
    # Resolve extension filter for prune mode
    exts_filter: set[str] | None = None
    if getattr(ns, 'cache_exts', None):
        try:
            import re as _re
            raw = str(ns.cache_exts)
            # Allow comma and/or whitespace separated entries, ignore empty, normalize leading dots
            parts = [x.strip().lstrip('.') for x in _re.split(r'[\s,]+', raw) if x and x.strip()]
            if parts:
                exts_filter = set(parts)
        except Exception:
            exts_filter = None

    pruned_by_counts = {"header": 0, "name": 0}
    for t in targets:
        for d in _find_cache_dirs(t):
            key = str(d.resolve()) if d.exists() else str(d)
            if key in seen:
                continue
            seen.add(key)
            if getattr(ns, 'cache_prune', False):
                # Only remove stale files within the cache directory
                try:
                    for p in d.iterdir():
                        if not p.is_file():
                            continue
                        name = p.name
                        parts = name.split('.')
                        # Expected pattern: <base>.<pyver>.<elver...>.<ext>
                        if len(parts) < 4:
                            continue
                        ext = parts[-1]
                        name_pyver = parts[1]  # 'pyXY'
                        name_elver = '.'.join(parts[2:-1])
                        if ext not in ("elc", "elbc"):
                            continue
                        if exts_filter is not None and ext not in exts_filter:
                            continue
                        # Filename-based staleness
                        stale_by_name = (name_pyver != cur_py_tag) or (name_elver != cur_el_ver)
                        # Header-based staleness (preferred when available)
                        stale_by_header = None
                        hdr_py = None
                        hdr_el = None
                        try:
                            with p.open('rb') as _fh:
                                first = _fh.readline()
                            import json as _json2
                            hdr = _json2.loads(first.decode('utf-8')) if first else None
                            if isinstance(hdr, dict):
                                hv = hdr.get('el_version')
                                hp = hdr.get('py_version')
                                if isinstance(hv, str) and hv and isinstance(hp, str) and hp:
                                    hdr_el = hv
                                    hdr_py = hp
                                    stale_by_header = (hp != cur_py_tag) or (hv != cur_el_ver)
                                else:
                                    stale_by_header = None
                        except Exception:
                            stale_by_header = None
                        is_stale = stale_by_header if (stale_by_header is not None) else stale_by_name
                        if is_stale:
                            # Build details (kept only for JSON output)
                            detail: dict[str, object] = {
                                "path": str(p),
                                "by": "header" if (stale_by_header is not None) else "name",
                                "expected": {"py": cur_py_tag, "el": cur_el_ver},
                                "found": {"py": hdr_py or name_pyver, "el": hdr_el or name_elver},
                            }
                            by_key = "header" if (stale_by_header is not None) else "name"
                            pruned_by_counts[by_key] += 1
                            if getattr(ns, 'cache_dry_run', False):
                                pruned_files.append(str(p))
                                pruned_details.append(detail)
                                removed_files += 1
                                continue
                            try:
                                p.unlink()
                                pruned_files.append(str(p))
                                pruned_details.append(detail)
                                removed_files += 1
                            except Exception:
                                failed.append(str(p))
                                continue
                except Exception:
                    # If we can't iterate this directory, mark it failed only if prune wasn't dry-run
                    if not getattr(ns, 'cache_dry_run', False):
                        failed.append(key)
                # Do not remove directories in prune mode
                continue
            # Full clean mode: remove entire directory
            # Count files before removal (and honor dry-run)
            file_count = 0
            try:
                for p in d.rglob('*'):
                    if p.is_file():
                        file_count += 1
            except Exception:
                pass
            if getattr(ns, 'cache_dry_run', False):
                removed_dirs.append(key)
                removed_files += file_count
                continue
            try:
                removed_files += file_count
                shutil.rmtree(d, ignore_errors=False)
                removed_dirs.append(key)
            except Exception:
                failed.append(key)
                # Best-effort: continue cleaning other directories
                continue

    if ns.format == 'json':
        action = "cache.prune" if getattr(ns, 'cache_prune', False) else "cache.clean"
        print(_json.dumps({
            "action": action,
            "targets": [str(x) for x in targets],
            "removed_dirs": removed_dirs,
            "removed_files": removed_files,
            "pruned_files": pruned_files if getattr(ns, 'cache_prune', False) else [],
            "pruned_details": pruned_details if getattr(ns, 'cache_prune', False) else [],
            "pruned_by": pruned_by_counts if getattr(ns, 'cache_prune', False) else {"header": 0, "name": 0},
            "failed": failed,
            "summary": {
                "removed_dirs": len(removed_dirs),
                "removed_files": removed_files,
                "pruned_files": len(pruned_files) if getattr(ns, 'cache_prune', False) else 0,
            }
        }, ensure_ascii=False))
    else:
        if getattr(ns, 'cache_prune', False):
            if pruned_files:
                if getattr(ns, 'cache_dry_run', False):
                    print(f"Would prune {len(pruned_files)} stale cache file(s)")
                else:
                    print(f"Pruned {len(pruned_files)} stale cache file(s)")
                for p in pruned_files:
                    print(f" - {p}")
                print(f"Total pruned: {len(pruned_files)} file(s)")
            else:
                print("No stale cache files found")
        elif removed_dirs:
            print(f"Removed {len(removed_dirs)} cache directorie(s), ~{removed_files} file(s)")
            for p in removed_dirs:
                print(f" - {p}")
            print(f"Total removed: {len(removed_dirs)} directorie(s), {removed_files} file(s)")
        else:
            if getattr(ns, 'cache_dry_run', False):
                if removed_dirs:
                    print(f"Would remove {len(removed_dirs)} cache directorie(s), ~{removed_files} file(s)")
                    for p in removed_dirs:
                        print(f" - {p}")
                    print(f"Total would remove: {len(removed_dirs)} directorie(s), {removed_files} file(s)")
                else:
                    print("No __elcache__ directories found")
            else:
                print("No __elcache__ directories found")
