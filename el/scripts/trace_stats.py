from __future__ import annotations

"""
Summarize EL VM JSONL traces: totals, time range, rates, and top counts by fields.

Usage:
  python -m el.scripts.trace_stats TRACE.jsonl[.gz] [more files...] [--with-rotated]
    [--predicate EXPR] [--min-ts-ns N | --since DUR] [--count-by f1,f2,...]
    [--top N] [--sort asc|desc] [--percent] [--stats-tag TAG] [--out OUT.json]
            [--sum FIELD] [--sum-percent] [--format FMT] [--no-header] [--quiet-notes]

Notes:
  - --since uses the maximum ts_ns across inputs to compute a cutoff; use --min-ts-ns with stdin.
  - Input files can be gzip-compressed; rotation suffixes (.1, .2, ...) are supported with --with-rotated.
"""

from pathlib import Path
import sys
import json
import gzip
from typing import Iterable, Iterator, Tuple, Dict, List, Optional
from collections import Counter
from el.cli import VERSION as _CLI_VERSION  # tool version for provenance
import csv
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
    if not args:
        print('Usage: python -m el.scripts.trace_stats TRACE.jsonl[.gz] [more files...] [--with-rotated] [--predicate EXPR] [--min-ts-ns N | --since DUR] [--count-by f1,f2,...] [--top N] [--sort asc|desc] [--out OUT.json]', file=sys.stderr)
        return 2
    with_rotated = False
    pred_expr: Optional[str] = None
    min_ts_ns: Optional[int] = None
    since_expr: Optional[str] = None
    out_path: Optional[Path] = None
    files: List[str] = []  # allow '-' for stdin
    count_by: Optional[str] = None
    count_fields: Optional[List[str]] = None
    top_n: Optional[int] = 10
    sort_order = 'desc'
    sort_by: Optional[str] = None  # 'count' | 'sum'
    stats_tag: Optional[str] = None
    include_percent: bool = False
    sum_field: Optional[str] = None
    include_sum_percent: bool = False
    out_format: Optional[str] = 'json'  # json|ndjson|csv; only affects counts output when present
    csv_no_header: bool = False
    quiet_notes: bool = False
    i = 0
    while i < len(args):
        a = args[i]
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
        if a == '--count-by':
            if i + 1 >= len(args):
                print('Missing value for --count-by', file=sys.stderr)
                return 2
            count_by = args[i + 1]
            count_fields = [s for s in count_by.split(',') if s]
            i += 2
            continue
        if a == '--sum':
            if i + 1 >= len(args):
                print('Missing value for --sum', file=sys.stderr)
                return 2
            sum_field = args[i + 1]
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
            v = args[i + 1].lower()
            if v not in ('count', 'sum'):
                print("Invalid --sort-by; use 'count' or 'sum'", file=sys.stderr)
                return 2
            sort_by = v
            i += 2
            continue
        if a == '--percent':
            include_percent = True
            i += 1
            continue
        if a == '--out':
            if i + 1 >= len(args):
                print('Missing value for --out', file=sys.stderr)
                return 2
            out_path = Path(args[i + 1])
            i += 2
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
        if a == '--format':
            if i + 1 >= len(args):
                print('Missing value for --format', file=sys.stderr)
                return 2
            v = args[i + 1].lower()
            if v not in ('json', 'ndjson', 'csv'):
                print("Invalid --format; use 'json', 'ndjson', or 'csv'", file=sys.stderr)
                return 2
            out_format = v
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
        if a.startswith('--'):
            print(f'Unknown option: {a}', file=sys.stderr)
            return 2
        files.append(a)
        i += 1

    if not files:
        print('Provide TRACE file(s) or - for stdin', file=sys.stderr)
        return 2
    using_stdin = (len(files) == 1 and files[0] == '-')
    if using_stdin and with_rotated:
        print('--with-rotated cannot be used with stdin (-)', file=sys.stderr)
        return 2

    pred = compile_trace_predicate(pred_expr) if pred_expr else None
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
    # Handle --since into min_ts_ns using two-pass over files
    if since_expr is not None and min_ts_ns is None:
        if using_stdin:
            print('--since cannot be used with stdin (-); use --min-ts-ns instead', file=sys.stderr)
            return 2
        dur_ns = parse_duration_to_ns(since_expr)
        if dur_ns is None:
            print('Invalid --since value; expected like 10s, 5m, 2h, 1d or seconds', file=sys.stderr)
            return 2
        expanded = list(_expand_rotated([Path(p) for p in files], with_rotated))
        max_ts = _compute_max_ts(expanded)
        if max_ts is not None:
            min_ts_ns = max(0, max_ts - dur_ns)

    out = sys.stdout if out_path is None else out_path.open('w', encoding='utf-8', newline='')
    total = 0
    min_seen: Optional[int] = None
    max_seen: Optional[int] = None
    # Aggregations
    single_counter: Optional[Counter[str]] = None
    multi_counter: Optional[Counter[Tuple[str, ...]]] = None
    sum_by_single: Optional[Dict[str, float]] = ({} if (sum_field and count_fields and len(count_fields) == 1) else None)
    sum_by_multi: Optional[Dict[Tuple[str, ...], float]] = ({} if (sum_field and count_fields and len(count_fields) > 1) else None)
    values_map: Dict[Tuple[str, ...], List[object]] = {}
    if count_fields:
        if len(count_fields) == 1:
            single_counter = Counter()
        else:
            multi_counter = Counter()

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
                    continue
                t = obj.get('ts_ns', None)
                if min_ts_ns is not None:
                    if not isinstance(t, int) or t < min_ts_ns:
                        continue
                if pred is not None and not pred(obj):
                    continue
                total += 1
                if isinstance(t, int):
                    if min_seen is None or t < min_seen:
                        min_seen = t
                    if max_seen is None or t > max_seen:
                        max_seen = t
                if count_fields:
                    if len(count_fields) == 1 and single_counter is not None:
                        fld = count_fields[0]
                        val = obj.get(fld)
                        key = json.dumps(val, ensure_ascii=False, sort_keys=True)
                        single_counter[key] += 1
                        if sum_field and sum_by_single is not None:
                            sval = obj.get(sum_field)
                            try:
                                fval = float(sval)
                            except Exception:
                                fval = 0.0
                            sum_by_single[key] = sum_by_single.get(key, 0.0) + fval
                    elif multi_counter is not None:
                        vals_out: List[object] = []
                        key_elems: List[str] = []
                        for fld in count_fields:
                            v = obj.get(fld)
                            vals_out.append(v)
                            key_elems.append(json.dumps(v, ensure_ascii=False, sort_keys=True))
                        tkey = tuple(key_elems)
                        multi_counter[tkey] += 1
                        if sum_field and sum_by_multi is not None:
                            sval = obj.get(sum_field)
                            try:
                                fval = float(sval)
                            except Exception:
                                fval = 0.0
                            sum_by_multi[tkey] = sum_by_multi.get(tkey, 0.0) + fval
                        if tkey not in values_map:
                            values_map[tkey] = vals_out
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
                                continue
                            t = obj.get('ts_ns', None)
                            if min_ts_ns is not None:
                                if not isinstance(t, int) or t < min_ts_ns:
                                    continue
                            if pred is not None and not pred(obj):
                                continue
                            total += 1
                            if isinstance(t, int):
                                if min_seen is None or t < min_seen:
                                    min_seen = t
                                if max_seen is None or t > max_seen:
                                    max_seen = t
                            if count_fields:
                                if len(count_fields) == 1 and single_counter is not None:
                                    fld = count_fields[0]
                                    val = obj.get(fld)
                                    key = json.dumps(val, ensure_ascii=False, sort_keys=True)
                                    single_counter[key] += 1
                                    if sum_field and sum_by_single is not None:
                                        sval = obj.get(sum_field)
                                        try:
                                            fval = float(sval)
                                        except Exception:
                                            fval = 0.0
                                        sum_by_single[key] = sum_by_single.get(key, 0.0) + fval
                                elif multi_counter is not None:
                                    vals_out: List[object] = []
                                    key_elems: List[str] = []
                                    for fld in count_fields:
                                        v = obj.get(fld)
                                        vals_out.append(v)
                                        key_elems.append(json.dumps(v, ensure_ascii=False, sort_keys=True))
                                    tkey = tuple(key_elems)
                                    multi_counter[tkey] += 1
                                    if sum_field and sum_by_multi is not None:
                                        sval = obj.get(sum_field)
                                        try:
                                            fval = float(sval)
                                        except Exception:
                                            fval = 0.0
                                        sum_by_multi[tkey] = sum_by_multi.get(tkey, 0.0) + fval
                                    if tkey not in values_map:
                                        values_map[tkey] = vals_out
                except Exception:
                    continue
        summary: Dict[str, object] = {
            'total': total,
        }
        # Provenance
        summary['generated_by'] = {
            'tool': 'trace_stats',
            'version': _CLI_VERSION or 'unknown',
        }
        # Static metadata: tag and trace (single file case)
        if stats_tag:
            summary['tag'] = stats_tag
        try:
            if not using_stdin and len(files) == 1:
                summary['trace'] = Path(files[0]).name
        except Exception:
            pass
        if min_seen is not None:
            summary['min_ts_ns'] = min_seen
        if max_seen is not None:
            summary['max_ts_ns'] = max_seen
        if min_seen is not None and max_seen is not None and max_seen >= min_seen:
            dur = max_seen - min_seen
            summary['duration_ns'] = dur
            if dur > 0:
                summary['rate_per_sec'] = total * 1e9 / dur
        # Attach counts if requested; when --format is ndjson/csv, emit counts-only instead of full JSON summary
        if single_counter is not None:
            items = list(single_counter.items())
            if sort_by == 'sum' and sum_field and sum_by_single is not None:
                items.sort(key=lambda kv: (sum_by_single.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_single.get(kv[0], 0.0), kv[0]))
            else:
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            if top_n is not None and top_n >= 0:
                items = items[:top_n]
            total_counts = max(1, sum(single_counter.values()))
            total_sum = None
            if sum_field and sum_by_single is not None:
                try:
                    total_sum = float(sum(sum_by_single.values()))
                except Exception:
                    total_sum = 0.0
            res = []
            for k, v in items:
                row: Dict[str, object] = {'value': json.loads(k), 'count': v}
                if include_percent:
                    row['percent'] = 100.0 * v / total_counts
                if sum_field and sum_by_single is not None:
                    row['sum'] = sum_by_single.get(k, 0.0)
                    if include_sum_percent and total_sum:
                        row['sum_percent'] = 100.0 * float(sum_by_single.get(k, 0.0)) / (total_sum if total_sum != 0 else 1.0)
                res.append(row)
            if out_format == 'json':
                summary['counts'] = res
            elif out_format == 'ndjson':
                if not quiet_notes:
                    try:
                        print('--format=ndjson: emitting counts rows only (summary omitted)', file=sys.stderr)
                    except Exception:
                        pass
                for row in res:
                    out.write(json.dumps(row, ensure_ascii=False) + '\n')
                # Skip writing summary
                out = out  # no-op
                return 0
            elif out_format == 'csv':
                if not quiet_notes:
                    try:
                        print('--format=csv: emitting counts rows only (summary omitted)', file=sys.stderr)
                    except Exception:
                        pass
                writer = csv.writer(out)
                headers = ['value', 'count']
                if sum_field:
                    headers.append('sum')
                if include_percent:
                    headers.append('percent')
                if include_sum_percent and sum_field:
                    headers.append('sum_percent')
                if not csv_no_header:
                    writer.writerow(headers)
                for row in res:
                    vals = [row.get('value'), row.get('count')]
                    if sum_field:
                        vals.append(row.get('sum'))
                    if include_percent:
                        vals.append(row.get('percent'))
                    if include_sum_percent and sum_field:
                        vals.append(row.get('sum_percent'))
                    if isinstance(vals[0], list):
                        vals[0] = json.dumps(vals[0], ensure_ascii=False)
                    writer.writerow(vals)
                return 0
        elif multi_counter is not None:
            items = list(multi_counter.items())
            if sort_by == 'sum' and sum_field and sum_by_multi is not None:
                items.sort(key=lambda kv: (sum_by_multi.get(kv[0], 0.0), kv[0]) if sort_order == 'asc' else (-sum_by_multi.get(kv[0], 0.0), kv[0]))
            else:
                items.sort(key=lambda kv: (kv[1], kv[0]) if sort_order == 'asc' else (-kv[1], kv[0]))
            if top_n is not None and top_n >= 0:
                items = items[:top_n]
            total_counts = max(1, sum(multi_counter.values()))
            total_sum = None
            if sum_field and sum_by_multi is not None:
                try:
                    total_sum = float(sum(sum_by_multi.values()))
                except Exception:
                    total_sum = 0.0
            res2 = []
            for k, v in items:
                row: Dict[str, object] = {'value': values_map.get(k, list(k)), 'count': v}
                if include_percent:
                    row['percent'] = 100.0 * v / total_counts
                if sum_field and sum_by_multi is not None:
                    row['sum'] = sum_by_multi.get(k, 0.0)
                    if include_sum_percent and total_sum:
                        row['sum_percent'] = 100.0 * float(sum_by_multi.get(k, 0.0)) / (total_sum if total_sum != 0 else 1.0)
                res2.append(row)
            if out_format == 'json':
                summary['counts'] = res2
            elif out_format == 'ndjson':
                if not quiet_notes:
                    try:
                        print('--format=ndjson: emitting counts rows only (summary omitted)', file=sys.stderr)
                    except Exception:
                        pass
                for row in res2:
                    out.write(json.dumps(row, ensure_ascii=False) + '\n')
                return 0
            elif out_format == 'csv':
                if not quiet_notes:
                    try:
                        print('--format=csv: emitting counts rows only (summary omitted)', file=sys.stderr)
                    except Exception:
                        pass
                writer = csv.writer(out)
                headers = ['value', 'count']
                if sum_field:
                    headers.append('sum')
                if include_percent:
                    headers.append('percent')
                if include_sum_percent and sum_field:
                    headers.append('sum_percent')
                if not csv_no_header:
                    writer.writerow(headers)
                for row in res2:
                    vals = [row.get('value'), row.get('count')]
                    if sum_field:
                        vals.append(row.get('sum'))
                    if include_percent:
                        vals.append(row.get('percent'))
                    if include_sum_percent and sum_field:
                        vals.append(row.get('sum_percent'))
                    if isinstance(vals[0], list):
                        vals[0] = json.dumps(vals[0], ensure_ascii=False)
                    writer.writerow(vals)
                return 0
        # Default JSON summary when no counts or --format=json
        out.write(json.dumps(summary, ensure_ascii=False) + '\n')
    finally:
        if out is not sys.stdout:
            try:
                out.close()
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
