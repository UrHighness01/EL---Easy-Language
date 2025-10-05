from __future__ import annotations

"""
Filter JSONL traces (including rotated/gzipped) using EL's JSON predicate language.

Usage:
  python -m el.scripts.trace_grep --predicate "op==ADD and stack_size>=1" TRACE.jsonl[.gz] [more files...] [--with-rotated] [--out out.jsonl]

Options:
  --predicate EXPR     Filter expression (same language as --trace-json-filter)
  --with-rotated       For each file, also read <file>.1, <file>.2, ... until a gap
  --fields f1,f2,...   Project only these fields from each record
  --pretty             Pretty-print JSON with indentation
  --drop-non-json      Skip non-JSON lines silently (default: false)
  --out PATH           Write to PATH instead of stdout
    --count-by FIELD     Aggregate counts by a field instead of streaming records
    --top N              When used with --count-by, output only top N entries
    --sort asc|desc      Sort order for --count-by (default: desc)
        --min-ts-ns N        Keep only records with ts_ns >= N (skips records without ts_ns)
        --since DUR          Keep only records from the last duration relative to max ts_ns across inputs.
                                                 DUR examples: 10s, 5m, 2h, 1d (case-insensitive). Uses ts_ns field.
"""

from pathlib import Path
import sys
import json
import gzip
from typing import Iterable, Iterator
from collections import Counter

from el.trace_predicate import compile_trace_predicate


def _open_auto(path: Path):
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


def _expand_rotated(files: Iterable[Path], with_rotated: bool) -> Iterator[Path]:
    for base in files:
        if base.exists():
            yield base
        if with_rotated:
            i = 1
            while True:
                cand = Path(str(base) + f'.{i}')
                if not cand.exists():
                    break
                yield cand
                i += 1

def _parse_since(s: str) -> int | None:
    try:
        s = s.strip().lower()
        if not s:
            return None
        units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        # If endswith unit
        for u, mul in units.items():
            if s.endswith(u):
                val = float(s[:-1])
                return int(val * mul * 1_000_000_000)
        # Fallback: seconds as integer/float
        val = float(s)
        return int(val * 1_000_000_000)
    except Exception:
        return None

def _compute_max_ts(files: Iterable[Path]) -> int | None:
    max_ts: int | None = None
    for p in files:
        try:
            with _open_auto(p) as f:
                for line in f:
                    if not line:
                        continue
                    s = line.strip()
                    if not s:
                        continue
                    try:
                        obj = json.loads(s)
                    except Exception:
                        continue
                    t = obj.get('ts_ns', None)
                    if isinstance(t, int):
                        if max_ts is None or t > max_ts:
                            max_ts = t
        except Exception:
            continue
    return max_ts


def main(argv: list[str] | None = None) -> int:
    args = list(argv or sys.argv[1:])
    pred_expr = None
    with_rotated = False
    fields: list[str] | None = None
    pretty = False
    drop_non_json = False
    out_path: Path | None = None
    files: list[Path] = []
    count_by: str | None = None
    top_n: int | None = None
    sort_order: str = 'desc'
    min_ts_ns: int | None = None
    since_expr: str | None = None
    i = 0
    while i < len(args):
        a = args[i]
        if a == '--predicate':
            if i + 1 >= len(args):
                print('Missing value for --predicate', file=sys.stderr)
                return 2
            pred_expr = args[i + 1]
            i += 2
            continue
        if a == '--with-rotated':
            with_rotated = True
            i += 1
            continue
        if a == '--fields':
            if i + 1 >= len(args):
                print('Missing value for --fields', file=sys.stderr)
                return 2
            fields = [s for s in args[i + 1].split(',') if s]
            i += 2
            continue
        if a == '--pretty':
            pretty = True
            i += 1
            continue
        if a == '--drop-non-json':
            drop_non_json = True
            i += 1
            continue
        if a == '--out':
            if i + 1 >= len(args):
                print('Missing value for --out', file=sys.stderr)
                return 2
            out_path = Path(args[i + 1])
            i += 2
            continue
        if a == '--count-by':
            if i + 1 >= len(args):
                print('Missing value for --count-by', file=sys.stderr)
                return 2
            count_by = args[i + 1]
            i += 2
            continue
        if a == '--top':
            if i + 1 >= len(args):
                print('Missing value for --top', file=sys.stderr)
                return 2
            try:
                top_n = int(args[i + 1])
            except ValueError:
                print('Invalid --top value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--sort':
            if i + 1 >= len(args):
                print('Missing value for --sort', file=sys.stderr)
                return 2
            sort_order = args[i + 1].lower()
            if sort_order not in ('asc', 'desc'):
                print('Invalid --sort value; use asc or desc', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--min-ts-ns':
            if i + 1 >= len(args):
                print('Missing value for --min-ts-ns', file=sys.stderr)
                return 2
            try:
                min_ts_ns = int(args[i + 1])
            except ValueError:
                print('Invalid --min-ts-ns value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--since':
            if i + 1 >= len(args):
                print('Missing value for --since', file=sys.stderr)
                return 2
            since_expr = args[i + 1]
            i += 2
            continue
        if a.startswith('--'):
            print(f'Unknown option: {a}', file=sys.stderr)
            return 2
        files.append(Path(a))
        i += 1

    if not files:
        print('Usage: python -m el.scripts.trace_grep --predicate "..." TRACE.jsonl[.gz] [...]\n  See docs: docs/trace.md', file=sys.stderr)
        return 2

    pred = compile_trace_predicate(pred_expr) if pred_expr else None
    # If --since provided, compute cutoff based on max ts across expanded files
    if since_expr is not None and min_ts_ns is None:
        dur_ns = _parse_since(since_expr)
        if dur_ns is None:
            print('Invalid --since value; expected like 10s, 5m, 2h, 1d or seconds', file=sys.stderr)
            return 2
        # Expand files once to compute max ts
        expanded = list(_expand_rotated(files, with_rotated))
        max_ts = _compute_max_ts(expanded)
        if max_ts is not None:
            min_ts_ns = max(0, max_ts - dur_ns)
        else:
            # No ts found; nothing to output
            min_ts_ns = None
    out = sys.stdout if out_path is None else out_path.open('w', encoding='utf-8')
    counter: Counter[str] | None = Counter() if count_by else None
    try:
        for p in _expand_rotated(files, with_rotated):
            try:
                with _open_auto(p) as f:
                    for line in f:
                        if not line:
                            continue
                        s = line.strip()
                        if not s:
                            continue
                        try:
                            obj = json.loads(s)
                        except Exception:
                            if drop_non_json:
                                continue
                            # pass through raw line when we don't project or pretty-print
                            if fields is None and not pretty and pred is None:
                                out.write(line)
                            continue
                        if min_ts_ns is not None:
                            t = obj.get('ts_ns', None)
                            if not isinstance(t, int) or t < min_ts_ns:
                                continue
                        if pred is not None and not pred(obj):
                            continue
                        if counter is not None and count_by:
                            val = obj.get(count_by)
                            # Convert non-hashable or complex values to string keys
                            if isinstance(val, (str, int, float, bool)) or val is None:
                                key = val
                            else:
                                key = json.dumps(val, ensure_ascii=False, sort_keys=True)
                            counter[str(key)] += 1
                        else:
                            if fields is not None:
                                obj = {k: obj.get(k) for k in fields}
                            if pretty:
                                out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                            else:
                                out.write(json.dumps(obj, ensure_ascii=False) + '\n')
            except Exception:
                # Skip unreadable files
                continue
        # If in aggregation mode, emit counts once
        if counter is not None:
            items = list(counter.items())
            items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            if top_n is not None and top_n >= 0:
                items = items[:top_n]
            result = [{"value": k, "count": v} for k, v in items]
            out.write(json.dumps(result, ensure_ascii=False) + '\n')
    finally:
        if out is not sys.stdout:
            try:
                out.close()
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
