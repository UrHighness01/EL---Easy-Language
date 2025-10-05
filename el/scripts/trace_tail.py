from __future__ import annotations

"""
Tail EL VM JSONL traces, optionally following across rotations.

Usage:
  python -m el.scripts.trace_tail [--no-follow] [--from-start] [--with-rotated] \
    [--predicate EXPR] [--fields f1,f2,...] [--pretty] [--drop-non-json] \
    [--poll-ms 200] [--max-records N] [--min-ts-ns N] TRACE.jsonl[.gz] [--out out.jsonl]

Notes:
  - Following gzip-compressed files is supported but may be less efficient.
  - For tests or batch use, --no-follow reads current content and exits.
"""

from pathlib import Path
import sys
import time
import json
import gzip
import os
from typing import Optional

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


def _parse_since(s: str) -> int | None:
    try:
        s = s.strip().lower()
        if not s:
            return None
        units = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
        for u, mul in units.items():
            if s.endswith(u):
                val = float(s[:-1])
                return int(val * mul * 1_000_000_000)
        val = float(s)
        return int(val * 1_000_000_000)
    except Exception:
        return None


def _compute_max_ts_in_file(path: Path) -> int | None:
    max_ts: int | None = None
    try:
        with _open_auto(path) as f:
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
    except FileNotFoundError:
        pass
    except Exception:
        pass
    return max_ts


def _read_once(path: Path, pred, fields, pretty: bool, drop_non_json: bool, out, min_ts_ns: int | None = None) -> int:
    """Read a file fully once, applying predicate and projection; return number of output records written."""
    count = 0
    try:
        with _open_auto(path) as f:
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
                    if fields is None and not pretty and pred is None:
                        out.write(line)
                        count += 1
                    continue
                if min_ts_ns is not None:
                    t = obj.get('ts_ns', None)
                    if not isinstance(t, int) or t < min_ts_ns:
                        continue
                if pred is not None and not pred(obj):
                    continue
                if fields is not None:
                    obj = {k: obj.get(k) for k in fields}
                if pretty:
                    out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                else:
                    out.write(json.dumps(obj, ensure_ascii=False) + '\n')
                count += 1
    except FileNotFoundError:
        pass
    return count


def _tail_follow(path: Path, pred, fields, pretty: bool, drop_non_json: bool, out, poll_ms: int, from_start: bool, max_records: Optional[int], min_ts_ns: int | None) -> int:
    """Follow a file, printing records as they arrive. Returns total records printed (subject to max_records)."""
    records = 0
    pos = 0
    last_stat = None
    while True:
        try:
            # Open each loop iteration to handle replacement-on-rotate on Windows
            with path.open('rb') as raw:
                stat = path.stat()
                if last_stat is None:
                    last_stat = stat
                # Reset if file shrank (rotation) or inode changed
                if pos > stat.st_size or (getattr(stat, 'st_ino', None) and getattr(last_stat, 'st_ino', None) and stat.st_ino != last_stat.st_ino):
                    pos = 0
                if not from_start and pos == 0:
                    pos = stat.st_size
                # Wrap raw with text reader as utf-8
                raw.seek(pos)
                # Stream new bytes as text lines
                # For gzip, re-open via _open_auto and read to end, then compute new pos as raw.tell()
                is_gz = path.suffix == '.gz' or path.name.endswith('.jsonl.gz')
                if is_gz:
                    # Fall back to full re-read, counting decompressed bytes only for progression.
                    # This is less efficient but functional for moderate files.
                    wrote = _read_once(path, pred, fields, pretty, drop_non_json, out, min_ts_ns)
                    records += wrote
                    last_stat = stat
                else:
                    # Text iteration from current pos
                    with open(path, 'r', encoding='utf-8', errors='ignore') as tf:
                        tf.seek(pos)
                        for line in tf:
                            s = line.strip()
                            if not s:
                                pos = tf.tell()
                                continue
                            try:
                                obj = json.loads(s)
                            except Exception:
                                if drop_non_json:
                                    pos = tf.tell()
                                    continue
                                if fields is None and not pretty and pred is None:
                                    out.write(line)
                                    records += 1
                                pos = tf.tell()
                                if max_records is not None and records >= max_records:
                                    return records
                                continue
                            if min_ts_ns is not None:
                                t = obj.get('ts_ns', None)
                                if not isinstance(t, int) or t < min_ts_ns:
                                    pos = tf.tell()
                                    continue
                            if pred is not None and not pred(obj):
                                pos = tf.tell()
                                continue
                            if fields is not None:
                                obj = {k: obj.get(k) for k in fields}
                            if pretty:
                                out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                            else:
                                out.write(json.dumps(obj, ensure_ascii=False) + '\n')
                            records += 1
                            pos = tf.tell()
                            if max_records is not None and records >= max_records:
                                return records
                    last_stat = stat
        except FileNotFoundError:
            # Wait for file to appear
            pass
        # Exit conditions
        if max_records is not None and records >= max_records:
            return records
        time.sleep(max(0.0, poll_ms / 1000.0))


def main(argv: list[str] | None = None) -> int:
    args = list(argv or sys.argv[1:])
    if not args:
        print('Usage: python -m el.scripts.trace_tail [--no-follow] [--from-start] [--with-rotated] [--predicate "..."] TRACE.jsonl[.gz] [--out OUT]', file=sys.stderr)
        return 2
    follow = True
    from_start = False
    with_rotated = False
    pred_expr = None
    fields: list[str] | None = None
    pretty = False
    drop_non_json = False
    poll_ms = 200
    max_records: Optional[int] = None
    out_path: Path | None = None
    files: list[Path] = []
    i = 0
    min_ts_ns: Optional[int] = None
    since_expr: Optional[str] = None
    while i < len(args):
        a = args[i]
        if a == '--no-follow':
            follow = False
            i += 1
            continue
        if a == '--from-start':
            from_start = True
            i += 1
            continue
        if a == '--with-rotated':
            with_rotated = True
            i += 1
            continue
        if a == '--predicate':
            if i + 1 >= len(args):
                print('Missing value for --predicate', file=sys.stderr)
                return 2
            pred_expr = args[i + 1]
            i += 2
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
        if a == '--poll-ms':
            if i + 1 >= len(args):
                print('Missing value for --poll-ms', file=sys.stderr)
                return 2
            try:
                poll_ms = int(args[i + 1])
            except ValueError:
                print('Invalid --poll-ms value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--max-records':
            if i + 1 >= len(args):
                print('Missing value for --max-records', file=sys.stderr)
                return 2
            try:
                max_records = int(args[i + 1])
            except ValueError:
                print('Invalid --max-records value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--out':
            if i + 1 >= len(args):
                print('Missing value for --out', file=sys.stderr)
                return 2
            out_path = Path(args[i + 1])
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
        print('Provide a TRACE file path', file=sys.stderr)
        return 2
    if len(files) > 1 and follow:
        print('Following multiple files is not supported', file=sys.stderr)
        return 2

    pred = compile_trace_predicate(pred_expr) if pred_expr else None
    # If --since is provided and --min-ts-ns not set, compute cutoff
    if since_expr is not None and min_ts_ns is None:
        dur_ns = _parse_since(since_expr)
        if dur_ns is None:
            print('Invalid --since value; expected like 10s, 5m, 2h, 1d or seconds', file=sys.stderr)
            return 2
        if follow:
            # Compute max ts in current content of the base file
            max_ts = _compute_max_ts_in_file(files[0])
            if max_ts is not None:
                min_ts_ns = max(0, max_ts - dur_ns)
        else:
            # Batch mode: include rotated if requested
            max_ts_overall: Optional[int] = None
            if with_rotated:
                idx = 0
                while True:
                    p = files[0] if idx == 0 else Path(str(files[0]) + f'.{idx}')
                    if not p.exists():
                        break
                    t = _compute_max_ts_in_file(p)
                    if t is not None and (max_ts_overall is None or t > max_ts_overall):
                        max_ts_overall = t
                    idx += 1
            else:
                max_ts_overall = _compute_max_ts_in_file(files[0])
            if max_ts_overall is not None:
                min_ts_ns = max(0, max_ts_overall - dur_ns)
    out = sys.stdout if out_path is None else out_path.open('w', encoding='utf-8')
    wrote = 0
    try:
        if follow:
            wrote = _tail_follow(files[0], pred, fields, pretty, drop_non_json, out, poll_ms, from_start, max_records, min_ts_ns)
        else:
            # Batch mode: optional include rotated suffixes
            if with_rotated:
                idx = 0
                while True:
                    p = files[0] if idx == 0 else Path(str(files[0]) + f'.{idx}')
                    if not p.exists():
                        break
                    wrote += _read_once(p, pred, fields, pretty, drop_non_json, out, min_ts_ns)
                    idx += 1
            else:
                wrote = _read_once(files[0], pred, fields, pretty, drop_non_json, out, min_ts_ns)
    finally:
        if out is not sys.stdout:
            try:
                out.close()
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
