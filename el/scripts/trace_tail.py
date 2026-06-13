from __future__ import annotations

"""
Tail EL VM JSONL traces, optionally following across rotations.

Usage:
    python -m el.scripts.trace_tail [--no-follow] [--from-start] [--with-rotated] \
    [--predicate EXPR] [--fields f1,f2,...] [--pretty] [--drop-non-json] \
        [--poll-ms 200] [--max-records N] [--min-ts-ns N] [--stats] [--stats-interval-ms 1000] [--stats-to PATH] [--stats-pretty] [--quiet] \
        TRACE.jsonl[.gz] [--out out.jsonl]

Notes:
  - Following gzip-compressed files is supported but may be less efficient.
  - For tests or batch use, --no-follow reads current content and exits.
        - When --stats is enabled, a summary is emitted at exit (batch) or periodically (follow). Use --stats-to to write JSON snapshots to a file. Use --stats-pretty for human-readable stderr snapshots.
        - Use --quiet to suppress streaming of trace records when you only want stats.
"""

from pathlib import Path
import sys
import time
import json
import gzip
import os
from typing import Optional, Tuple, Dict
from datetime import datetime, timezone
from el.cli import VERSION as _CLI_VERSION  # provenance version
try:
    import tomllib  # Python 3.11+
except ImportError:
    try:
        import tomli as tomllib  # type: ignore
    except ImportError:
        tomllib = None  # type: ignore
from collections import deque

from el.trace_predicate import compile_trace_predicate
from el.scripts.timeutil import parse_duration_to_ns


# Module-level stats state for tail snapshots
_stats: Optional[Dict[str, int]] = None
_stats_meta: Optional[Dict[str, str]] = None
_recent_ts: Optional[deque] = None
_window_ns: Optional[int] = None
_ema_rate: Optional[float] = None
_ema_alpha: Optional[float] = None
_last_ts_for_ema: Optional[int] = None

def _make_snapshot() -> Optional[Dict[str, object]]:
    global _stats
    if _stats is None:
        return None
    total = _stats.get('total', 0)
    snap: Dict[str, object] = {'total': total}
    mn: Optional[int] = _stats.get('min_ts_ns', None)
    mx: Optional[int] = _stats.get('max_ts_ns', None)
    if mn is not None:
        snap['min_ts_ns'] = mn
    if mx is not None:
        snap['max_ts_ns'] = mx
    if mn is not None and mx is not None and mx >= mn:
        dur: int = mx - mn
        snap['duration_ns'] = dur
        if dur > 0:
            snap['rate_per_sec'] = total * 1e9 / dur
    # EMA-based rate (optional)
    global _ema_rate
    try:
        if isinstance(_ema_rate, (int, float)):
            snap['rate_ema_per_sec'] = float(_ema_rate)
    except Exception:
        pass
    # Sliding-window rate based on ts_ns values
    global _recent_ts, _window_ns
    if _window_ns and _window_ns > 0 and _recent_ts is not None:
        try:
            # compute cutoff using current max ts if available, otherwise latest in deque
            ref = mx
            if ref is None and len(_recent_ts) > 0:
                ref = int(_recent_ts[-1])
            if isinstance(ref, int):
                cutoff = max(0, ref - int(_window_ns))
                # Count entries >= cutoff (deque kept pruned)
                wcount = 0
                for t in _recent_ts:
                    if isinstance(t, int) and t >= cutoff:
                        wcount += 1
                snap['window_count'] = wcount
                win_dur = _window_ns
                if win_dur > 0:
                    snap['rate_window_per_sec'] = wcount * 1e9 / float(win_dur)
        except Exception:
            pass
    return snap

def _emit_stats_snapshot(sink) -> None:
    snap = _make_snapshot()
    if snap is None:
        return
    # Add emission metadata
    try:
        snap['emitted_ns'] = time.monotonic_ns()
        snap['emitted_at'] = datetime.now(timezone.utc).isoformat()
    except Exception:
        pass
    # Provenance metadata
    try:
        snap['generated_by'] = {
            'tool': 'trace_tail',
            'version': _CLI_VERSION or 'unknown',
        }
    except Exception:
        pass
    # Add static metadata like tag/trace
    global _stats_meta
    try:
        if _stats_meta:
            snap.update(_stats_meta)
    except Exception:
        pass
    try:
        sink.write(json.dumps(snap, ensure_ascii=False) + '\n')
        sink.flush()
    except Exception:
        pass

def _emit_stats_pretty(sink) -> None:
    """Emit a human-friendly single-line stats summary."""
    snap = _make_snapshot()
    if not snap:
        return
    total = snap.get('total', 0)
    dur_ns = snap.get('duration_ns')
    rate = snap.get('rate_per_sec')
    mn = snap.get('min_ts_ns')
    mx = snap.get('max_ts_ns')
    parts = [f"total={total}"]
    if isinstance(dur_ns, int):
        parts.append(f"duration={dur_ns/1e9:.3f}s")
    if isinstance(rate, (int, float)):
        parts.append(f"rate={rate:.1f}/s")
    if isinstance(mn, int) and isinstance(mx, int):
        parts.append(f"ts=[{mn},{mx}]")
    line = "[trace_tail stats] " + " ".join(parts) + "\n"
    try:
        sink.write(line)
        sink.flush()
    except Exception:
        pass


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
    return parse_duration_to_ns(s)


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


def _read_once(path: Path, pred, fields, pretty: bool, drop_non_json: bool, out, min_ts_ns: int | None = None, quiet: bool = False) -> int:
    """Read a file fully once, applying predicate and projection; return number of output records written.
    When stats are enabled via outer closure, update _stats dict.
    """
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
                    if not quiet and fields is None and not pretty and pred is None:
                        out.write(line)
                        count += 1
                        if _stats is not None:
                            _stats['total'] = int(_stats.get('total', 0)) + 1
                    continue
                if min_ts_ns is not None:
                    t = obj.get('ts_ns', None)
                    if not isinstance(t, int) or t < min_ts_ns:
                        continue
                if pred is not None and not pred(obj):
                    continue
                # Stats: track before projection
                if _stats is not None:
                    _stats['total'] = int(_stats.get('total', 0)) + 1
                    t = obj.get('ts_ns', None)
                    if isinstance(t, int):
                        mn = _stats.get('min_ts_ns')
                        mx = _stats.get('max_ts_ns')
                        if mn is None or t < int(mn):
                            _stats['min_ts_ns'] = t
                        if mx is None or t > int(mx):
                            _stats['max_ts_ns'] = t
                        # Maintain recent ts deque for window stats
                        if _recent_ts is not None:
                            _recent_ts.append(t)
                            # prune older than cutoff relative to latest
                            if _window_ns and _window_ns > 0:
                                cutoff = t - int(_window_ns)
                                while _recent_ts and isinstance(_recent_ts[0], int) and _recent_ts[0] < cutoff:
                                    _recent_ts.popleft()
                        # EMA update
                        global _ema_alpha, _ema_rate, _last_ts_for_ema
                        if _ema_alpha and _ema_alpha > 0:
                            if _last_ts_for_ema is not None and t > _last_ts_for_ema:
                                dt = t - _last_ts_for_ema
                                if dt > 0:
                                    inst_rate = 1e9 / float(dt)
                                    if _ema_rate is None:
                                        _ema_rate = inst_rate
                                    else:
                                        _ema_rate = float(_ema_alpha) * inst_rate + (1.0 - float(_ema_alpha)) * float(_ema_rate)
                            _last_ts_for_ema = t
                if not quiet and fields is not None:
                    obj = {k: obj.get(k) for k in fields}
                if not quiet and pretty:
                    out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                elif not quiet:
                    out.write(json.dumps(obj, ensure_ascii=False) + '\n')
                count += 1
    except FileNotFoundError:
        pass
    return count


def _tail_follow(path: Path, pred, fields, pretty: bool, drop_non_json: bool, out, poll_ms: int, from_start: bool, max_records: Optional[int], min_ts_ns: int | None, stats: bool, stats_interval_ms: int, stats_json_sink, quiet: bool, emit_pretty_to_stderr: bool, emit_json_to_stderr: bool) -> int:
    """Follow a file, printing records as they arrive. Returns total records printed (subject to max_records)."""
    records = 0
    pos = 0
    last_stat = None
    last_stats_emit_ns = time.monotonic_ns()
    interval_ns = max(1, stats_interval_ms) * 1_000_000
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
                    wrote = _read_once(path, pred, fields, pretty, drop_non_json, out, min_ts_ns, quiet)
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
                                if not quiet and fields is None and not pretty and pred is None:
                                    out.write(line)
                                    records += 1
                                    if _stats is not None:
                                        _stats['total'] = int(_stats.get('total', 0)) + 1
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
                            if _stats is not None:
                                _stats['total'] = int(_stats.get('total', 0)) + 1
                                t = obj.get('ts_ns', None)
                                if isinstance(t, int):
                                    mn = _stats.get('min_ts_ns')
                                    mx = _stats.get('max_ts_ns')
                                    if mn is None or t < int(mn):
                                        _stats['min_ts_ns'] = t
                                    if mx is None or t > int(mx):
                                        _stats['max_ts_ns'] = t
                                    # Maintain recent ts deque for window stats
                                    if _recent_ts is not None:
                                        _recent_ts.append(t)
                                        if _window_ns and _window_ns > 0:
                                            cutoff = t - int(_window_ns)
                                            while _recent_ts and isinstance(_recent_ts[0], int) and _recent_ts[0] < cutoff:
                                                _recent_ts.popleft()
                                    # EMA update
                                    global _ema_alpha, _ema_rate, _last_ts_for_ema
                                    if _ema_alpha and _ema_alpha > 0:
                                        if _last_ts_for_ema is not None and t > _last_ts_for_ema:
                                            dt = t - _last_ts_for_ema
                                            if dt > 0:
                                                inst_rate = 1e9 / float(dt)
                                                if _ema_rate is None:
                                                    _ema_rate = inst_rate
                                                else:
                                                    _ema_rate = float(_ema_alpha) * inst_rate + (1.0 - float(_ema_alpha)) * float(_ema_rate)
                                        _last_ts_for_ema = t
                            if not quiet and fields is not None:
                                obj = {k: obj.get(k) for k in fields}
                            if not quiet and pretty:
                                out.write(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')
                            elif not quiet:
                                out.write(json.dumps(obj, ensure_ascii=False) + '\n')
                            records += 1
                            pos = tf.tell()
                            if max_records is not None and records >= max_records:
                                return records
                    last_stat = stat
        except FileNotFoundError:
            # Wait for file to appear
            pass
        # Periodic stats
        if stats:
            now = time.monotonic_ns()
            if now - last_stats_emit_ns >= interval_ns:
                if emit_pretty_to_stderr:
                    _emit_stats_pretty(sys.stderr)
                if stats_json_sink is not None:
                    _emit_stats_snapshot(stats_json_sink)
                elif emit_json_to_stderr and not emit_pretty_to_stderr:
                    _emit_stats_snapshot(sys.stderr)
                last_stats_emit_ns = now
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
    stats = False
    stats_interval_ms = 1000
    stats_to: Optional[Path] = None
    stats_pretty = False
    no_stats_pretty = False
    quiet = False
    stats_tag: Optional[str] = None
    window_ms: Optional[int] = None
    ema_alpha: Optional[float] = None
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
        if a == '--stats':
            stats = True
            i += 1
            continue
        if a == '--stats-interval-ms':
            if i + 1 >= len(args):
                print('Missing value for --stats-interval-ms', file=sys.stderr)
                return 2
            try:
                stats_interval_ms = int(args[i + 1])
            except ValueError:
                print('Invalid --stats-interval-ms value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--stats-to':
            if i + 1 >= len(args):
                print('Missing value for --stats-to', file=sys.stderr)
                return 2
            stats_to = Path(args[i + 1])
            i += 2
            continue
        if a == '--stats-pretty':
            stats_pretty = True
            i += 1
            continue
        if a == '--quiet':
            quiet = True
            i += 1
            continue
        if a == '--stats-only':
            stats = True
            quiet = True
            i += 1
            continue
        if a == '--no-stats-pretty':
            no_stats_pretty = True
            i += 1
            continue
        if a == '--stats-tag':
            if i + 1 >= len(args):
                print('Missing value for --stats-tag', file=sys.stderr)
                return 2
            stats_tag = args[i + 1]
            i += 2
            continue
        if a == '--window-ms':
            if i + 1 >= len(args):
                print('Missing value for --window-ms', file=sys.stderr)
                return 2
            try:
                window_ms = int(args[i + 1])
            except ValueError:
                print('Invalid --window-ms value', file=sys.stderr)
                return 2
            i += 2
            continue
        if a == '--ema-alpha':
            if i + 1 >= len(args):
                print('Missing value for --ema-alpha', file=sys.stderr)
                return 2
            try:
                ema_alpha = float(args[i + 1])
            except ValueError:
                print('Invalid --ema-alpha value', file=sys.stderr)
                return 2
            if not (ema_alpha > 0.0 and ema_alpha <= 1.0):
                print('--ema-alpha must be in the range (0,1]', file=sys.stderr)
                return 2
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
    # Optional config: read el.toml for defaults (tag, pretty behavior)
    cfg = {}
    try:
        cfg_path = Path('el.toml')
        if tomllib is not None and cfg_path.exists():
            with cfg_path.open('rb') as f:
                cfg = tomllib.load(f)
    except Exception:
        cfg = {}
    # Apply defaults only if not provided on CLI
    try:
        if stats_tag is None:
            t = None
            try:
                t = cfg.get('trace', {}).get('tag')
            except Exception:
                t = None
            if not t:
                try:
                    t = cfg.get('trace_tools', {}).get('tag')
                except Exception:
                    t = None
            if isinstance(t, str) and t:
                stats_tag = t
        # Pretty defaults: explicit flags still win
        if not stats_pretty and not no_stats_pretty:
            sp = None
            try:
                sp = cfg.get('trace_tools', {}).get('stats_pretty')
            except Exception:
                sp = None
            if isinstance(sp, bool) and sp:
                stats_pretty = True
        # Disable auto-pretty via config
        ap = None
        try:
            ap = cfg.get('trace_tools', {}).get('auto_pretty')
        except Exception:
            ap = None
        if isinstance(ap, bool) and ap is False:
            no_stats_pretty = True
    except Exception:
        pass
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
    # Stats state and sink
    global _stats, _stats_meta
    _stats = {} if stats or stats_to is not None else None
    _stats_meta = None
    global _recent_ts, _window_ns
    _recent_ts = (deque() if _stats is not None else None)
    _window_ns = (int(window_ms) * 1_000_000 if (window_ms is not None and window_ms > 0) else None)
    # Initialize EMA state if stats mode is active
    global _ema_alpha, _ema_rate, _last_ts_for_ema
    if _stats is not None:
        _ema_alpha = float(ema_alpha) if (ema_alpha is not None and ema_alpha > 0.0) else None
        _ema_rate = None
        _last_ts_for_ema = None
    stats_json_sink = None
    emit_pretty_to_stderr = False
    emit_json_to_stderr = False
    # Open stats sinks and decide rendering targets
    if _stats is not None:
        # Build static metadata snapshot
        meta: Dict[str, str] = {}
        try:
            if files:
                meta['trace'] = files[0].name
        except Exception:
            pass
        if stats_tag:
            meta['tag'] = stats_tag
        _stats_meta = meta if meta else None
        if stats_to is not None:
            stats_json_sink = stats_to.open('a', encoding='utf-8')
        if stats:
            # Decide stderr rendering
            is_tty = False
            try:
                is_tty = bool(getattr(sys.stderr, 'isatty', lambda: False)())
            except Exception:
                is_tty = False
            if stats_pretty:
                emit_pretty_to_stderr = True
            elif not no_stats_pretty and stats_to is None and is_tty:
                emit_pretty_to_stderr = True
            emit_json_to_stderr = (stats_to is None and not emit_pretty_to_stderr)
    wrote = 0
    try:
        if follow:
            wrote = _tail_follow(files[0], pred, fields, pretty, drop_non_json, out, poll_ms, from_start, max_records, min_ts_ns, bool(_stats), stats_interval_ms, stats_json_sink, quiet, emit_pretty_to_stderr, emit_json_to_stderr)
        else:
            # Batch mode: optional include rotated suffixes
            if with_rotated:
                idx = 0
                while True:
                    p = files[0] if idx == 0 else Path(str(files[0]) + f'.{idx}')
                    if not p.exists():
                        break
                    wrote += _read_once(p, pred, fields, pretty, drop_non_json, out, min_ts_ns, quiet)
                    idx += 1
            else:
                wrote = _read_once(files[0], pred, fields, pretty, drop_non_json, out, min_ts_ns, quiet)
            # Emit one snapshot at end for batch mode
            if _stats is not None and (emit_pretty_to_stderr or stats_json_sink is not None or emit_json_to_stderr):
                if emit_pretty_to_stderr:
                    _emit_stats_pretty(sys.stderr)
                if stats_json_sink is not None:
                    _emit_stats_snapshot(stats_json_sink)
                elif emit_json_to_stderr and not emit_pretty_to_stderr:
                    _emit_stats_snapshot(sys.stderr)
    finally:
        if out is not sys.stdout:
            try:
                out.close()
            except Exception:
                pass
        if _stats is not None and stats_json_sink not in (None, sys.stderr):
            try:
                stats_json_sink.close()
            except Exception:
                pass
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
