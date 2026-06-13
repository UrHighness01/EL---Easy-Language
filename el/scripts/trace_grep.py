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
        --sum FIELD          Sum numeric FIELD (optionally grouped by --count-by)
    --top N              When used with --count-by, output only top N entries
    --sort asc|desc      Sort order for --count-by (default: desc)
    --sort-by WHAT       When aggregating, choose primary metric: 'count' or 'sum' (default behavior prefers sum when --sum is used)
        --percent            When used with --count-by, include percentage of each group's count relative to total matched records
    --sum-percent        When used with --count-by and --sum, include percentage of each group's sum relative to total sum
    --format FMT         Output format for aggregated results: json|ndjson|csv (default: json). Streaming mode only supports json/ndjson. When metadata wrapper is requested, json is forced.
    --no-header          When using --format=csv, omit the header row.
    --quiet-notes        Suppress informational notes on stderr (e.g., wrapper forcing JSON output).
        --min-ts-ns N        Keep only records with ts_ns >= N (skips records without ts_ns)
        --since DUR          Keep only records from the last duration relative to max ts_ns across inputs.
                                                 DUR examples: 10s, 5m, 2h, 1d (case-insensitive). Uses ts_ns field.
"""

from pathlib import Path
import sys
import json
import gzip
from typing import Iterable, Iterator, Tuple, Dict, List
from collections import Counter
import csv
from el.cli import VERSION as _CLI_VERSION  # provenance version
try:
    import tomllib  # Python 3.11+
except ImportError:
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore

from el.trace_predicate import compile_trace_predicate
from el.scripts.timeutil import parse_duration_to_ns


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
    return parse_duration_to_ns(s)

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
    files: list[str] = []  # allow '-' for stdin
    count_by: str | None = None
    count_fields: List[str] | None = None
    sum_field: str | None = None
    top_n: int | None = None
    sort_order: str = 'desc'
    sort_by: str | None = None  # 'count' | 'sum' | None
    min_ts_ns: int | None = None
    since_expr: str | None = None
    i = 0
    stats_tag: str | None = None
    force_wrap: bool = False
    include_percent: bool = False
    include_sum_percent: bool = False
    out_format: str = 'json'  # json | ndjson | csv (csv limited to aggregated without wrapper)
    csv_no_header: bool = False
    quiet_notes: bool = False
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
            count_fields = [s for s in count_by.split(',') if s]
            if not count_fields:
                print('Invalid --count-by value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--sum':
            if i + 1 >= len(args):
                print('Missing value for --sum', file=sys.stderr)
                return 2
            sum_field = args[i + 1]
            if not sum_field:
                print('Invalid --sum value', file=sys.stderr)
                return 2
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
        if a == '--sort-by':
            if i + 1 >= len(args):
                print('Missing value for --sort-by', file=sys.stderr)
                return 2
            sort_by = args[i + 1].lower()
            if sort_by not in ('count', 'sum'):
                print("Invalid --sort-by; use 'count' or 'sum'", file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--percent':
            include_percent = True
            i += 1
            continue
        if a == '--sum-percent':
            include_sum_percent = True
            i += 1
            continue
        if a == '--stats-tag':
            if i + 1 >= len(args):
                print('Missing value for --stats-tag', file=sys.stderr)
                return 2
            stats_tag = args[i + 1]
            i += 2
            continue
        if a == '--wrap':
            force_wrap = True
            i += 1
            continue
        if a == '--format':
            if i + 1 >= len(args):
                print('Missing value for --format', file=sys.stderr)
                return 2
            out_format = args[i + 1].lower()
            if out_format not in ('json', 'ndjson', 'csv'):
                print("Invalid --format; use 'json', 'ndjson', or 'csv'", file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--no-header':
            csv_no_header = True
            i += 1
            continue
        if a == '--quiet-notes':
            quiet_notes = True
            i += 1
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
        files.append(a)
        i += 1

    if not files:
        print('Usage: python -m el.scripts.trace_grep --predicate "..." TRACE.jsonl[.gz] [...]\n  See docs: docs/trace.md', file=sys.stderr)
        return 2
    # Stdin handling
    using_stdin = (len(files) == 1 and files[0] == '-')
    if using_stdin and with_rotated:
        print('--with-rotated cannot be used with stdin (-)', file=sys.stderr)
        return 2

    # Config: default stats tag from el.toml when not provided
    if stats_tag is None:
        try:
            cfg_path = Path('el.toml')
            if tomllib is not None and cfg_path.exists():
                with cfg_path.open('rb') as f:
                    cfg = tomllib.load(f)
                t = None
                try:
                    t = cfg.get('trace_tools', {}).get('tag')
                except Exception:
                    t = None
                if isinstance(t, str) and t:
                    stats_tag = t
        except Exception:
            pass

    pred = compile_trace_predicate(pred_expr) if pred_expr else None
    # If --since provided, compute cutoff based on max ts across expanded files
    if since_expr is not None and min_ts_ns is None:
        if using_stdin:
            print('--since cannot be used with stdin (-); use --min-ts-ns instead', file=sys.stderr)
            return 2
        dur_ns = _parse_since(since_expr)
        if dur_ns is None:
            print('Invalid --since value; expected like 10s, 5m, 2h, 1d or seconds', file=sys.stderr)
            return 2
        # Expand files once to compute max ts
        expanded = list(_expand_rotated([Path(p) for p in files], with_rotated))
        max_ts = _compute_max_ts(expanded)
        if max_ts is not None:
            min_ts_ns = max(0, max_ts - dur_ns)
        else:
            # No ts found; nothing to output
            min_ts_ns = None
    out = sys.stdout if out_path is None else out_path.open('w', encoding='utf-8', newline='')
    # Aggregation structures
    counter: Counter[str] | None = None
    counter_multi: Counter[Tuple[str, ...]] | None = None
    values_map: Dict[Tuple[str, ...], List[object]] = {}
    # Determine streaming vs aggregation mode
    streaming_mode = (count_fields is None and sum_field is None)
    # Sum aggregations
    sum_total: float | None = (0.0 if (sum_field is not None and not count_fields) else None)
    sum_by_single: Dict[str, float] | None = ({} if (sum_field is not None and count_fields and len(count_fields) == 1) else None)
    sum_by_multi: Dict[Tuple[str, ...], float] | None = ({} if (sum_field is not None and count_fields and len(count_fields) > 1) else None)
    if count_fields:
        if len(count_fields) == 1:
            counter = Counter()
        else:
            counter_multi = Counter()
    try:
        if using_stdin:
            f = sys.stdin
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
                    if streaming_mode and fields is None and not pretty and pred is None:
                        out.write(line)
                    continue
                if min_ts_ns is not None:
                    t = obj.get('ts_ns', None)
                    if not isinstance(t, int) or t < min_ts_ns:
                        continue
                if pred is not None and not pred(obj):
                    continue
                if count_fields:
                    if len(count_fields) == 1 and counter is not None:
                        fld = count_fields[0]
                        val = obj.get(fld)
                        if isinstance(val, (str, int, float, bool)) or val is None:
                            key = str(val)
                        else:
                            key = json.dumps(val, ensure_ascii=False, sort_keys=True)
                        counter[key] += 1
                        if sum_field is not None and sum_by_single is not None:
                            sval = obj.get(sum_field)
                            try:
                                fval = float(sval)
                            except Exception:
                                fval = 0.0
                            sum_by_single[key] = sum_by_single.get(key, 0.0) + fval
                    elif counter_multi is not None:
                        vals_out: List[object] = []
                        key_elems: List[str] = []
                        for fld in count_fields:
                            v = obj.get(fld)
                            vals_out.append(v)
                            key_elems.append(json.dumps(v, ensure_ascii=False, sort_keys=True))
                        tkey = tuple(key_elems)
                        counter_multi[tkey] += 1
                        if sum_field is not None and sum_by_multi is not None:
                            sval = obj.get(sum_field)
                            try:
                                fval = float(sval)
                            except Exception:
                                fval = 0.0
                            sum_by_multi[tkey] = sum_by_multi.get(tkey, 0.0) + fval
                        if tkey not in values_map:
                            values_map[tkey] = vals_out
                else:
                    # Sum first
                    if sum_total is not None and sum_field is not None:
                        sval = obj.get(sum_field)
                        try:
                            sum_total += float(sval)
                        except Exception:
                            pass
                    if streaming_mode:
                        if fields is not None:
                            obj = {k: obj.get(k) for k in fields}
                        if pretty:
                            out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                        else:
                            out.write(json.dumps(obj, ensure_ascii=False) + '\n')
        else:
            for p in _expand_rotated([Path(p) for p in files], with_rotated):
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
                                if streaming_mode and fields is None and not pretty and pred is None:
                                    out.write(line)
                                continue
                            if min_ts_ns is not None:
                                t = obj.get('ts_ns', None)
                                if not isinstance(t, int) or t < min_ts_ns:
                                    continue
                            if pred is not None and not pred(obj):
                                continue
                            if count_fields:
                                if len(count_fields) == 1 and counter is not None:
                                    fld = count_fields[0]
                                    val = obj.get(fld)
                                    if isinstance(val, (str, int, float, bool)) or val is None:
                                        key = str(val)
                                    else:
                                        key = json.dumps(val, ensure_ascii=False, sort_keys=True)
                                    counter[key] += 1
                                    if sum_field is not None and sum_by_single is not None:
                                        sval = obj.get(sum_field)
                                        try:
                                            fval = float(sval)
                                        except Exception:
                                            fval = 0.0
                                        sum_by_single[key] = sum_by_single.get(key, 0.0) + fval
                                elif counter_multi is not None:
                                    vals_out: List[object] = []
                                    key_elems: List[str] = []
                                    for fld in count_fields:
                                        v = obj.get(fld)
                                        vals_out.append(v)
                                        key_elems.append(json.dumps(v, ensure_ascii=False, sort_keys=True))
                                    tkey = tuple(key_elems)
                                    counter_multi[tkey] += 1
                                    if sum_field is not None and sum_by_multi is not None:
                                        sval = obj.get(sum_field)
                                        try:
                                            fval = float(sval)
                                        except Exception:
                                            fval = 0.0
                                        sum_by_multi[tkey] = sum_by_multi.get(tkey, 0.0) + fval
                                    # Store representative output values for this key (first occurrence is fine)
                                    if tkey not in values_map:
                                        values_map[tkey] = vals_out
                            else:
                                # Sum first (before any projection)
                                if sum_total is not None and sum_field is not None:
                                    sval = obj.get(sum_field)
                                    try:
                                        sum_total += float(sval)
                                    except Exception:
                                        pass
                                # Only stream when not aggregating
                                if streaming_mode:
                                    if fields is not None:
                                        obj = {k: obj.get(k) for k in fields}
                                    if pretty:
                                        out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                                    else:
                                        out.write(json.dumps(obj, ensure_ascii=False) + '\n')
                except Exception:
                    # Skip unreadable files
                    continue
        # Build optional metadata for aggregated outputs
        meta: Dict[str, object] | None = ({} if force_wrap else None)
        if stats_tag is not None:
            if meta is None:
                meta = {}
            meta['tag'] = stats_tag
            if not using_stdin and len(files) == 1:
                try:
                    meta['trace'] = Path(files[0]).name
                except Exception:
                    pass
        elif force_wrap:
            # Include trace name if single file even without tag
            if not using_stdin and len(files) == 1:
                try:
                    meta['trace'] = Path(files[0]).name  # type: ignore[index]
                except Exception:
                    pass
        # If in aggregation mode, emit counts once
        if counter is not None:
            items = list(counter.items())
            # Sorting: honor --sort-by when provided; otherwise, prefer sum when available, else count
            if sort_by == 'sum' and sum_field is not None and sum_by_single is not None:
                items.sort(key=lambda kv: (sum_by_single.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_single.get(kv[0], 0.0), kv[0]))
            elif sort_by == 'count':
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            elif sum_field is not None and sum_by_single is not None:
                items.sort(key=lambda kv: (sum_by_single.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_single.get(kv[0], 0.0), kv[0]))
            else:
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            if top_n is not None and top_n >= 0:
                items = items[:top_n]
            total_counts = max(1, sum(v for _, v in counter.items()))
            total_sum = None
            if sum_field is not None and sum_by_single is not None:
                total_sum = sum(sum_by_single.values())
                if total_sum is None:
                    total_sum = 0.0
                if not isinstance(total_sum, (int, float)):
                    try:
                        total_sum = float(total_sum)
                    except Exception:
                        total_sum = 0.0
            result = []
            for k, v in items:
                row = {"value": k, "count": v}
                if sum_field is not None and sum_by_single is not None:
                    row["sum"] = sum_by_single.get(k, 0.0)
                if include_percent:
                    row["percent"] = (100.0 * v / total_counts)
                if include_sum_percent and sum_field is not None and sum_by_single is not None and total_sum:
                    sv = sum_by_single.get(k, 0.0)
                    denom = total_sum if total_sum != 0 else 1.0
                    try:
                        row["sum_percent"] = 100.0 * float(sv) / float(denom)
                    except Exception:
                        row["sum_percent"] = 0.0
                result.append(row)
            if meta is not None:
                if out_format != 'json':
                    # Wrapper is JSON-only; optionally note and force JSON
                    if not quiet_notes:
                        try:
                            print('--format ignored: wrapper forces JSON output', file=sys.stderr)
                        except Exception:
                            pass
                # Explicitly annotate to keep value type broad for update()
                out_obj: Dict[str, object] = {"counts": result}
                # Provenance and totals
                out_obj['generated_by'] = { 'tool': 'trace_grep', 'version': _CLI_VERSION or 'unknown' }
                out_obj['total_count'] = int(sum(v for _, v in counter.items()))
                if sum_field is not None and sum_by_single is not None:
                    try:
                        out_obj['total_sum'] = float(sum(sum_by_single.values()))
                    except Exception:
                        out_obj['total_sum'] = 0.0
                out_obj.update(meta)
                out.write(json.dumps(out_obj, ensure_ascii=False) + '\n')
            else:
                if out_format == 'json':
                    out.write(json.dumps(result, ensure_ascii=False) + '\n')
                elif out_format == 'ndjson':
                    for row in result:
                        out.write(json.dumps(row, ensure_ascii=False) + '\n')
                elif out_format == 'csv':
                    writer = csv.writer(out)
                    headers = ['value', 'count']
                    if sum_field is not None:
                        headers.append('sum')
                    if include_percent:
                        headers.append('percent')
                    if include_sum_percent and sum_field is not None:
                        headers.append('sum_percent')
                    if not csv_no_header:
                        writer.writerow(headers)
                    for row in result:
                        vals = [row.get('value'), row.get('count')]
                        if sum_field is not None:
                            vals.append(row.get('sum'))
                        if include_percent:
                            vals.append(row.get('percent'))
                        if include_sum_percent and sum_field is not None:
                            vals.append(row.get('sum_percent'))
                        # For multi-field values, serialize as JSON to keep structure readable in CSV
                        if isinstance(vals[0], list):
                            vals[0] = json.dumps(vals[0], ensure_ascii=False)
                        writer.writerow(vals)
        elif counter_multi is not None:
            items = list(counter_multi.items())
            # Sorting: honor --sort-by when provided; otherwise, prefer sum when available, else count
            if sort_by == 'sum' and sum_field is not None and sum_by_multi is not None:
                items.sort(key=lambda kv: (sum_by_multi.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_multi.get(kv[0], 0.0), kv[0]))
            elif sort_by == 'count':
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            elif sum_field is not None and sum_by_multi is not None:
                items.sort(key=lambda kv: (sum_by_multi.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_multi.get(kv[0], 0.0), kv[0]))
            else:
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            if top_n is not None and top_n >= 0:
                items = items[:top_n]
            total_counts = max(1, sum(counter_multi.values()))
            total_sum = None
            if sum_field is not None and sum_by_multi is not None:
                total_sum = sum(sum_by_multi.values())
                if total_sum is None:
                    total_sum = 0.0
                if not isinstance(total_sum, (int, float)):
                    try:
                        total_sum = float(total_sum)
                    except Exception:
                        total_sum = 0.0
            result = []
            for k, v in items:
                row = {"value": values_map.get(k, list(k)), "count": v}
                if sum_field is not None and sum_by_multi is not None:
                    row["sum"] = sum_by_multi.get(k, 0.0)
                if include_percent:
                    row["percent"] = (100.0 * v / total_counts)
                if include_sum_percent and sum_field is not None and sum_by_multi is not None and total_sum:
                    sv = sum_by_multi.get(k, 0.0)
                    denom = total_sum if total_sum != 0 else 1.0
                    try:
                        row["sum_percent"] = 100.0 * float(sv) / float(denom)
                    except Exception:
                        row["sum_percent"] = 0.0
                result.append(row)
            if meta is not None:
                if out_format != 'json':
                    if not quiet_notes:
                        try:
                            print('--format ignored: wrapper forces JSON output', file=sys.stderr)
                        except Exception:
                            pass
                # Explicitly annotate to keep value type broad for update()
                out_obj: Dict[str, object] = {"counts": result}
                # Provenance and totals
                out_obj['generated_by'] = { 'tool': 'trace_grep', 'version': _CLI_VERSION or 'unknown' }
                out_obj['total_count'] = int(sum(counter_multi.values()))
                if sum_field is not None and sum_by_multi is not None:
                    try:
                        out_obj['total_sum'] = float(sum(sum_by_multi.values()))
                    except Exception:
                        out_obj['total_sum'] = 0.0
                out_obj.update(meta)
                out.write(json.dumps(out_obj, ensure_ascii=False) + '\n')
            else:
                if out_format == 'json':
                    out.write(json.dumps(result, ensure_ascii=False) + '\n')
                elif out_format == 'ndjson':
                    for row in result:
                        out.write(json.dumps(row, ensure_ascii=False) + '\n')
                elif out_format == 'csv':
                    writer = csv.writer(out)
                    headers = ['value', 'count']
                    if sum_field is not None:
                        headers.append('sum')
                    if include_percent:
                        headers.append('percent')
                    if include_sum_percent and sum_field is not None:
                        headers.append('sum_percent')
                    if not csv_no_header:
                        writer.writerow(headers)
                    for row in result:
                        vals = [row.get('value'), row.get('count')]
                        if sum_field is not None:
                            vals.append(row.get('sum'))
                        if include_percent:
                            vals.append(row.get('percent'))
                        if include_sum_percent and sum_field is not None:
                            vals.append(row.get('sum_percent'))
                        if isinstance(vals[0], list):
                            vals[0] = json.dumps(vals[0], ensure_ascii=False)
                        writer.writerow(vals)
        elif sum_total is not None and sum_field is not None:
            # No grouping, emit total sum across all matched records
            if meta is not None:
                # Explicitly annotate to keep value type broad for update()
                out_obj: Dict[str, object] = {"sum": sum_total}
                # Provenance
                out_obj['generated_by'] = { 'tool': 'trace_grep', 'version': _CLI_VERSION or 'unknown' }
                out_obj.update(meta)
                out.write(json.dumps(out_obj, ensure_ascii=False) + '\n')
            else:
                if out_format == 'json' or out_format == 'ndjson':
                    out.write(json.dumps({"sum": sum_total}, ensure_ascii=False) + '\n')
                elif out_format == 'csv':
                    writer = csv.writer(out)
                    writer.writerow(['sum'])
                    writer.writerow([sum_total])
    finally:
        if out is not sys.stdout:
            try:
                out.close()
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
