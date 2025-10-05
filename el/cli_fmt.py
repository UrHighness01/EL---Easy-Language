from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import sys
import glob
import fnmatch

from .formatter import format_source


def handle_fmt(ns, cfg: Dict[str, Any]) -> None:
    # Stdin/stdout mode
    if getattr(ns, 'stdin', False) or (ns.paths and len(ns.paths) == 1 and ns.paths[0] == '-'):
        original = sys.stdin.read()
        fmt_tabw = int(cfg.get('fmt', {}).get('tab_width', 4) or 4)
        fmt_final = bool(cfg.get('fmt', {}).get('ensure_final_newline', True))
        fmt_trail = cfg.get('fmt', {}).get('max_trailing_blank_lines', None)
        if isinstance(fmt_trail, bool):
            fmt_trail = int(bool(fmt_trail))
        elif isinstance(fmt_trail, (int, float)):
            try:
                fmt_trail = max(0, int(fmt_trail))
            except Exception:
                fmt_trail = None
        else:
            fmt_trail = None
        formatted = format_source(original, tab_width=fmt_tabw, ensure_final_newline=fmt_final, max_trailing_blank_lines=fmt_trail)
        sys.stdout.write(formatted)
        return

    # Expand globs and directories
    file_set: set[Path] = set()
    for pattern in ns.paths or []:
        p = Path(pattern)
        if p.is_dir():
            for f in p.rglob("*.el"):
                if f.is_file():
                    file_set.add(f)
            continue
        matched = [Path(x) for x in glob.glob(pattern, recursive=True)]
        if matched:
            for f in matched:
                if f.is_file():
                    file_set.add(f)
            continue
        file_set.add(p)

    # Apply ignore from .elfmtignore
    fmt_ignore: list[str] = []
    li = Path(".elfmtignore")
    if li.exists():
        try:
            for line in li.read_text(encoding='utf-8').splitlines():
                s = line.strip()
                if not s or s.startswith('#'):
                    continue
                fmt_ignore.append(s)
        except Exception:
            pass
    if fmt_ignore:
        def _is_ignored(path: Path) -> bool:
            p = path.as_posix()
            return any(fnmatch.fnmatch(p, pat) for pat in fmt_ignore)
        file_set = {f for f in file_set if not _is_ignored(f)}

    # Formatter options
    did_change = False
    results_for_json = [] if ns.format == 'json' else []
    fmt_tabw = int(cfg.get('fmt', {}).get('tab_width', 4) or 4)
    fmt_final = bool(cfg.get('fmt', {}).get('ensure_final_newline', True))
    fmt_trail = cfg.get('fmt', {}).get('max_trailing_blank_lines', None)
    if isinstance(fmt_trail, bool):
        fmt_trail = int(bool(fmt_trail))
    elif isinstance(fmt_trail, (int, float)):
        try:
            fmt_trail = max(0, int(fmt_trail))
        except Exception:
            fmt_trail = None
    else:
        fmt_trail = None

    for path in sorted(file_set):
        try:
            original = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"File not found: {path}", file=sys.stderr)
            continue
        formatted = format_source(original, tab_width=fmt_tabw, ensure_final_newline=fmt_final, max_trailing_blank_lines=fmt_trail)
        changed = (formatted != original)
        if changed:
            did_change = True
        if ns.format == 'json':
            fmt_item: dict[str, object] = {"file": str(path), "changed": changed, "written": False}
            if changed:
                if ns.write:
                    try:
                        path.write_text(formatted, encoding="utf-8")
                        fmt_item["written"] = True
                    except Exception:
                        fmt_item["written"] = False
                elif ns.diff:
                    import difflib
                    diff = difflib.unified_diff(
                        original.splitlines(keepends=True),
                        formatted.splitlines(keepends=True),
                        fromfile=str(path),
                        tofile=f"{path} (formatted)",
                    )
                    fmt_item["diff"] = ''.join(diff)
            results_for_json.append(fmt_item)
        else:
            if changed:
                if ns.write:
                    path.write_text(formatted, encoding="utf-8")
                else:
                    if ns.diff:
                        import difflib
                        diff = difflib.unified_diff(
                            original.splitlines(keepends=True),
                            formatted.splitlines(keepends=True),
                            fromfile=str(path),
                            tofile=f"{path} (formatted)",
                        )
                        sys.stdout.write(''.join(diff))
                    else:
                        print(f"--- {path}")
                        print(f"+++ {path} (formatted)")
                        print(formatted, end="")

    if ns.format == 'json':
        import json
        summary = {
            "scanned": len(results_for_json),
            "changed": sum(1 for x in results_for_json if bool(x.get("changed"))),
            "written": sum(1 for x in results_for_json if bool(x.get("written"))),
        }
        print(json.dumps({"files": results_for_json, "summary": summary}, ensure_ascii=False))
        if ns.check and did_change:
            sys.exit(1)
        return
    if ns.check and did_change:
        sys.exit(1)
