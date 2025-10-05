from __future__ import annotations

"""
Concatenate VM JSONL traces, transparently reading rotated and gzipped files.

Usage:
  python -m el.scripts.trace_cat TRACE.jsonl[.gz] [--out OUT.jsonl]

It will stream TRACE.jsonl, then TRACE.jsonl.1, TRACE.jsonl.2, ... in order
of creation (oldest first), auto-detecting gzip by extension (.gz) and content.
"""

import sys
from pathlib import Path
import gzip


def _open_auto(path: Path):
    # Auto-detect gzip via extension or magic header
    try:
        if path.suffix == '.gz' or path.name.endswith('.jsonl.gz'):
            return gzip.open(path, 'rt', encoding='utf-8')
        with path.open('rb') as f:
            head = f.read(2)
        if head == b'\x1f\x8b':
            return gzip.open(path, 'rt', encoding='utf-8')
    except Exception:
        pass
    return path.open('r', encoding='utf-8')


def main(argv: list[str] | None = None):
    args = argv or sys.argv[1:]
    if not args:
        print("Usage: python -m el.scripts.trace_cat TRACE.jsonl[.gz] [--out OUT.jsonl]", file=sys.stderr)
        return 2
    out_path = None
    files: list[Path] = []
    # Parse args simply; support multiple inputs and one optional --out PATH
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--out':
            if i + 1 < len(args):
                out_path = Path(args[i + 1])
                i += 2
                continue
            else:
                print("Missing value for --out", file=sys.stderr)
                return 2
        if a.startswith('--'):
            print(f"Unknown option: {a}", file=sys.stderr)
            return 2
        files.append(Path(a))
        i += 1
    if not files:
        print("Provide at least one trace base path", file=sys.stderr)
        return 2
    # Expand rotated sequence for each file: base, base.1, base.2, ... until hole
    seq: list[Path] = []
    for base in files:
        if base.exists():
            seq.append(base)
        i = 1
        while True:
            cand = Path(str(base) + f".{i}")
            if not cand.exists():
                break
            seq.append(cand)
            i += 1
    # Open output
    if out_path:
        out = out_path.open('w', encoding='utf-8')
    else:
        out = sys.stdout
    try:
        for p in seq:
            try:
                with _open_auto(p) as f:
                    for ln in f:
                        if ln:
                            out.write(ln)
            except Exception:
                # Skip unreadable files
                continue
    finally:
        try:
            if out is not sys.stdout:
                out.close()
        except Exception:
            pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
