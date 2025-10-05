from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path


def _parse_bool(s: str) -> bool:
    return s.strip().lower() in {"1", "true", "yes", "on"}


def _parse_simple_toml(text: str) -> dict:
    # Minimal parser for a single-level [trace_tools] table with simple types
    cfg: dict = {}
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line.strip("[]").strip()
            continue
        if section != "trace_tools":
            continue
        if "=" not in line:
            continue
        key, val = [p.strip() for p in line.split("=", 1)]
        if val.startswith(('"', "'")) and val.endswith(('"', "'")):
            cfg[key] = val[1:-1]
        elif val.lower() in {"true", "false", "yes", "no", "on", "off", "1", "0"}:
            cfg[key] = _parse_bool(val)
        else:
            try:
                cfg[key] = int(val)
            except ValueError:
                try:
                    cfg[key] = float(val)
                except ValueError:
                    cfg[key] = val
    return {"trace_tools": cfg} if cfg else {}


def load_trace_tools_config() -> dict:
    cfg_path = Path.cwd() / "el.toml"
    if not cfg_path.exists():
        return {}
    try:
        import tomllib  # type: ignore
        data = tomllib.loads(cfg_path.read_text(encoding="utf-8"))  # py311+
        return data.get("trace_tools", {}) or {}
    except Exception:
        # Fallback to a very small parser
        data = _parse_simple_toml(cfg_path.read_text(encoding="utf-8"))
        return data.get("trace_tools", {}) or {}


_DRY_RUN = False


def run_module(module: str, args: list[str]) -> int:
    cmd = [sys.executable, "-m", module, *args]
    if _DRY_RUN:
        # Print the exact command that would be executed
        print(" ".join(shlex.quote(c) for c in cmd))
        return 0
    proc = subprocess.run(cmd)
    return proc.returncode


def run_pipeline(cmd1: list[str], cmd2: list[str], compose_out: str | None = None, tee_stderr: str | None = None) -> int:
    if _DRY_RUN:
        preview = " ".join(shlex.quote(c) for c in cmd1) + " | " + " ".join(shlex.quote(c) for c in cmd2)
        if compose_out:
            preview += f" > {shlex.quote(compose_out)}"
        if tee_stderr:
            # Represent stderr redirection in preview
            preview += f" 2> {shlex.quote(tee_stderr)}"
        print(preview)
        return 0
    stderr_target = None
    out_target = None
    try:
        if tee_stderr:
            stderr_target = open(tee_stderr, "a", encoding="utf-8")
        if compose_out:
            out_target = open(compose_out, "w", encoding="utf-8")
        p1 = subprocess.Popen(cmd1, stdout=subprocess.PIPE, stderr=stderr_target or None)
        try:
            p2 = subprocess.Popen(
                cmd2,
                stdin=p1.stdout,
                stdout=out_target or None,
                stderr=stderr_target or None,
            )
            if p1.stdout is not None:
                p1.stdout.close()  # allow p1 to receive SIGPIPE if p2 exits
            rc2 = p2.wait()
            rc1 = p1.wait()
            return rc2 if rc2 != 0 else rc1
        finally:
            try:
                p1.kill()
            except Exception:
                pass
    finally:
        try:
            if out_target is not None:
                out_target.close()
        except Exception:
            pass
        try:
            if stderr_target is not None:
                stderr_target.close()
        except Exception:
            pass


def cmd_top_ops(ns: argparse.Namespace) -> int:
    args: list[str] = []
    if ns.with_rotated:
        args += ["--with-rotated"]
    if ns.predicate:
        args += ["--predicate", ns.predicate]
    args += ["--count-by", "op", "--top", str(ns.top), "--percent"]
    if ns.format:
        args += ["--format", ns.format]
    if ns.no_header:
        args += ["--no-header"]
    if ns.quiet_notes:
        args += ["--quiet-notes"]
    if ns.out:
        args += ["--out", ns.out]
    args += [*ns.traces]
    return run_module("el.scripts.trace_grep", args)


def cmd_sum_by(ns: argparse.Namespace) -> int:
    args: list[str] = []
    if ns.with_rotated:
        args += ["--with-rotated"]
    if ns.predicate:
        args += ["--predicate", ns.predicate]
    # Use grep for flexible grouping and formats when only aggregation is needed
    args += [
        "--count-by",
        ns.group_by,
        "--sum",
        ns.sum_field,
        "--sort-by",
        "sum",
    ]
    if ns.sum_percent:
        args += ["--sum-percent"]
    if ns.percent:
        args += ["--percent"]
    if ns.top:
        args += ["--top", str(ns.top)]
    if ns.format:
        args += ["--format", ns.format]
    if ns.no_header:
        args += ["--no-header"]
    if ns.quiet_notes:
        args += ["--quiet-notes"]
    if ns.out:
        args += ["--out", ns.out]
    args += [*ns.traces]
    return run_module("el.scripts.trace_grep", args)


def cmd_tail_window(ns: argparse.Namespace) -> int:
    args: list[str] = []
    if ns.no_follow:
        args += ["--no-follow"]
    if ns.from_start:
        args += ["--from-start"]
    if ns.with_rotated:
        args += ["--with-rotated"]
    if ns.predicate:
        args += ["--predicate", ns.predicate]
    if ns.since:
        args += ["--since", ns.since]
    if ns.min_ts_ns is not None:
        args += ["--min-ts-ns", str(ns.min_ts_ns)]
    args += ["--stats"]
    if ns.stats_to:
        args += ["--stats-to", ns.stats_to]
    if ns.stats_interval_ms:
        args += ["--stats-interval-ms", str(ns.stats_interval_ms)]
    if ns.stats_pretty:
        args += ["--stats-pretty"]
    if ns.quiet:
        args += ["--quiet"]
    if ns.window_ms:
        args += ["--window-ms", str(ns.window_ms)]
    if getattr(ns, "ema_alpha", None):
        args += ["--ema-alpha", str(ns.ema_alpha)]
    args += [ns.trace]
    return run_module("el.scripts.trace_tail", args)


def cmd_compose(ns: argparse.Namespace) -> int:
    # Build grep (stage 1): filtering/time constraints over input files
    grep_args: list[str] = []
    if ns.with_rotated:
        grep_args += ["--with-rotated"]
    if ns.predicate:
        grep_args += ["--predicate", ns.predicate]
    if ns.since:
        grep_args += ["--since", ns.since]
    if ns.min_ts_ns is not None:
        grep_args += ["--min-ts-ns", str(ns.min_ts_ns)]
    grep_args += [*ns.traces]
    # Build stats (stage 2): summarize from stdin
    stats_args: list[str] = ["-"]
    if ns.count_by:
        stats_args += ["--count-by", ns.count_by]
    if ns.sum_field:
        stats_args += ["--sum", ns.sum_field]
    if ns.sum_percent:
        stats_args += ["--sum-percent"]
    if ns.percent:
        stats_args += ["--percent"]
    if ns.sort_by:
        stats_args += ["--sort-by", ns.sort_by]
    if ns.sort:
        stats_args += ["--sort", ns.sort]
    if ns.top:
        stats_args += ["--top", str(ns.top)]
    if ns.format:
        stats_args += ["--format", ns.format]
    if ns.no_header:
        stats_args += ["--no-header"]
    if ns.quiet_notes:
        stats_args += ["--quiet-notes"]
    if ns.stats_tag:
        stats_args += ["--stats-tag", ns.stats_tag]
    if ns.out:
        stats_args += ["--out", ns.out]
    # Execute as a pipeline
    cmd1 = [sys.executable, "-m", "el.scripts.trace_grep", *grep_args]
    cmd2 = [sys.executable, "-m", "el.scripts.trace_stats", *stats_args]
    # If stats has its own --out, prefer that over compose_out redirection
    compose_out = None if ns.out else (ns.compose_out or None)
    tee_stderr = getattr(ns, "tee_stderr", None) or None
    return run_pipeline(cmd1, cmd2, compose_out=compose_out, tee_stderr=tee_stderr)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="trace-toolbox",
        description="Convenience wrapper for common EL trace workflows",
    )
    p.add_argument("--dry-run", action="store_true", help="Print the composed command and exit without running it")
    sub = p.add_subparsers(dest="cmd", required=True)

    # top-ops
    sp = sub.add_parser("top-ops", help="Top N opcodes by count with percent")
    sp.add_argument("traces", nargs="+", help="Trace JSONL files (support .gz)")
    sp.add_argument("--top", type=int, default=None)
    sp.add_argument("--predicate")
    sp.add_argument("--with-rotated", action="store_true")
    sp.add_argument("--format", choices=["json", "ndjson", "csv"])  # aggregation formats
    sp.add_argument("--no-header", action="store_true")
    sp.add_argument("--quiet-notes", dest="quiet_notes", action="store_true")
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_top_ops)

    # sum-by
    sp = sub.add_parser("sum-by", help="Group by a field and sum another, sorted by sum")
    sp.add_argument("traces", nargs="+", help="Trace JSONL files (support .gz)")
    sp.add_argument("--group-by", default="fn")
    sp.add_argument("--sum-field", default="dur_ns")
    sp.add_argument("--sum-percent", action="store_true")
    sp.add_argument("--percent", action="store_true")
    sp.add_argument("--top", type=int, default=None)
    sp.add_argument("--predicate")
    sp.add_argument("--with-rotated", action="store_true")
    sp.add_argument("--format", choices=["json", "ndjson", "csv"])  # aggregation formats
    sp.add_argument("--no-header", action="store_true")
    sp.add_argument("--quiet-notes", dest="quiet_notes", action="store_true")
    sp.add_argument("--out")
    sp.set_defaults(func=cmd_sum_by)

    # tail-window
    sp = sub.add_parser("tail-window", help="Tail with periodic stats and optional sliding-window rates")
    sp.add_argument("trace", help="Trace JSONL file (optionally .gz)")
    sp.add_argument("--no-follow", action="store_true")
    sp.add_argument("--from-start", action="store_true")
    sp.add_argument("--with-rotated", action="store_true")
    sp.add_argument("--predicate")
    sp.add_argument("--since", help="Duration like 10s, 5m, 2h")
    sp.add_argument("--min-ts-ns", type=int)
    sp.add_argument("--stats-to")
    sp.add_argument("--stats-interval-ms", type=int)
    sp.add_argument("--stats-pretty", action="store_true")
    sp.add_argument("--quiet", action="store_true", help="Suppress streaming records; stats only")
    sp.add_argument("--window-ms", type=int, help="Sliding window in ms for window_count/rate_window_per_sec")
    sp.add_argument("--ema-alpha", type=float, help="EMA smoothing factor in (0,1] to add rate_ema_per_sec")
    sp.set_defaults(func=cmd_tail_window)

    # compose: grep -> stats pipeline
    sp = sub.add_parser(
        "compose",
        help="Compose grep (filter) then stats (summarize) in one command; supports dry-run preview",
    )
    sp.add_argument("traces", nargs="+", help="Trace JSONL files (support .gz)")
    # filter stage (grep)
    sp.add_argument("--predicate")
    sp.add_argument("--with-rotated", action="store_true")
    sp.add_argument("--since", help="Duration like 10s, 5m, 2h")
    sp.add_argument("--min-ts-ns", type=int)
    # stats stage
    sp.add_argument("--count-by", dest="count_by")
    sp.add_argument("--sum-field", dest="sum_field")
    sp.add_argument("--sum-percent", action="store_true")
    sp.add_argument("--percent", action="store_true")
    sp.add_argument("--sort", choices=["asc", "desc"], help="Sort order for groups")
    sp.add_argument("--sort-by", choices=["count", "sum"], dest="sort_by")
    sp.add_argument("--top", type=int)
    sp.add_argument("--format", choices=["json", "ndjson", "csv"])  # affects counts output only
    sp.add_argument("--no-header", action="store_true")
    sp.add_argument("--quiet-notes", dest="quiet_notes", action="store_true")
    sp.add_argument("--stats-tag")
    sp.add_argument("--out")
    sp.add_argument(
        "--compose-out",
        help="Write the pipeline's stdout to a file (ignored when --out is provided to stats stage)",
    )
    sp.add_argument(
        "--tee-stderr",
        help="Redirect stderr from both stages to a log file (notes and warnings)",
    )
    sp.set_defaults(func=cmd_compose)

    # recipes (print-only guidance)
    def cmd_recipes(ns: argparse.Namespace) -> int:
        print("Recipes (copy/paste):\n")
        print("# Top N ops by count with percentages (CSV without header)")
        print("python -m el.scripts.trace_grep --count-by op --top 10 --percent --format csv --no-header TRACE.jsonl\n")
        print("# Sum time per function and show share of total (NDJSON rows)")
        print("python -m el.scripts.trace_grep --count-by fn --sum dur_ns --sum-percent --sort-by sum --format ndjson TRACE.jsonl\n")
        print("# Tail last 30s with periodic pretty stats and a 30s sliding window rate")
        print("python -m el.scripts.trace_tail --no-follow --since 30s --stats --stats-pretty --window-ms 30000 TRACE.jsonl\n")
        return 0

    sp = sub.add_parser("recipes", help="Print ready-to-use example commands")
    sp.set_defaults(func=cmd_recipes)

    return p


def _apply_config_defaults(ns: argparse.Namespace, cfg: dict) -> None:
    # Apply config only where the CLI hasn't provided a value
    # Common flags
    if getattr(ns, "format", None) is None and isinstance(cfg.get("format"), str):
        ns.format = cfg["format"]
    if not getattr(ns, "with_rotated", False) and cfg.get("with_rotated") is True:
        ns.with_rotated = True
    if not getattr(ns, "no_header", False) and cfg.get("no_header") is True:
        ns.no_header = True
    if not getattr(ns, "quiet_notes", False) and cfg.get("quiet_notes") is True:
        ns.quiet_notes = True
    if getattr(ns, "predicate", None) is None and isinstance(cfg.get("predicate"), str):
        ns.predicate = cfg["predicate"]
    if getattr(ns, "out", None) is None and isinstance(cfg.get("out"), str):
        ns.out = cfg["out"]

    # Subcommand-specific
    if ns.cmd == "top-ops":
        if getattr(ns, "top", None) is None:
            ns.top = int(cfg.get("top", 10))
    elif ns.cmd == "sum-by":
        if getattr(ns, "top", None) is None and "top" in cfg:
            ns.top = int(cfg["top"])  # optional
        if getattr(ns, "group_by", None) == "fn" and isinstance(cfg.get("group_by"), str):
            ns.group_by = cfg["group_by"]
        if getattr(ns, "sum_field", None) == "dur_ns" and isinstance(cfg.get("sum_field"), str):
            ns.sum_field = cfg["sum_field"]
        if not getattr(ns, "sum_percent", False) and cfg.get("sum_percent") is True:
            ns.sum_percent = True
        if not getattr(ns, "percent", False) and cfg.get("percent") is True:
            ns.percent = True
    elif ns.cmd == "tail-window":
        if not getattr(ns, "no_follow", False) and cfg.get("no_follow") is True:
            ns.no_follow = True
        if not getattr(ns, "from_start", False) and cfg.get("from_start") is True:
            ns.from_start = True
        if getattr(ns, "since", None) is None and isinstance(cfg.get("since"), str):
            ns.since = cfg["since"]
        if getattr(ns, "min_ts_ns", None) is None and isinstance(cfg.get("min_ts_ns"), int):
            ns.min_ts_ns = cfg["min_ts_ns"]
        if getattr(ns, "stats_to", None) is None and isinstance(cfg.get("stats_to"), str):
            ns.stats_to = cfg["stats_to"]
        if getattr(ns, "stats_interval_ms", None) is None and isinstance(cfg.get("stats_interval_ms"), int):
            ns.stats_interval_ms = cfg["stats_interval_ms"]
        if not getattr(ns, "stats_pretty", False) and cfg.get("stats_pretty") is True:
            ns.stats_pretty = True
        if not getattr(ns, "quiet", False) and cfg.get("quiet") is True:
            ns.quiet = True
        if getattr(ns, "window_ms", None) is None and isinstance(cfg.get("window_ms"), int):
            ns.window_ms = cfg["window_ms"]
        if getattr(ns, "ema_alpha", None) is None and isinstance(cfg.get("ema_alpha"), (int, float)):
            ns.ema_alpha = cfg["ema_alpha"]
    elif ns.cmd == "compose":
        if not getattr(ns, "with_rotated", False) and cfg.get("with_rotated") is True:
            ns.with_rotated = True
        if getattr(ns, "predicate", None) is None and isinstance(cfg.get("predicate"), str):
            ns.predicate = cfg["predicate"]
        if getattr(ns, "since", None) is None and isinstance(cfg.get("since"), str):
            ns.since = cfg["since"]
        if getattr(ns, "min_ts_ns", None) is None and isinstance(cfg.get("min_ts_ns"), int):
            ns.min_ts_ns = cfg["min_ts_ns"]
        if getattr(ns, "count_by", None) is None and isinstance(cfg.get("count_by"), str):
            ns.count_by = cfg["count_by"]
        if getattr(ns, "sum_field", None) is None and isinstance(cfg.get("sum_field"), str):
            ns.sum_field = cfg["sum_field"]
        if not getattr(ns, "sum_percent", False) and cfg.get("sum_percent") is True:
            ns.sum_percent = True
        if not getattr(ns, "percent", False) and cfg.get("percent") is True:
            ns.percent = True
        if getattr(ns, "sort", None) is None and isinstance(cfg.get("sort"), str):
            ns.sort = cfg["sort"]
        if getattr(ns, "sort_by", None) is None and isinstance(cfg.get("sort_by"), str):
            ns.sort_by = cfg["sort_by"]
        if getattr(ns, "top", None) is None and isinstance(cfg.get("top"), int):
            ns.top = cfg["top"]
        if getattr(ns, "format", None) is None and isinstance(cfg.get("format"), str):
            ns.format = cfg["format"]
        if not getattr(ns, "no_header", False) and cfg.get("no_header") is True:
            ns.no_header = True
        if not getattr(ns, "quiet_notes", False) and cfg.get("quiet_notes") is True:
            ns.quiet_notes = True
        if getattr(ns, "stats_tag", None) is None and isinstance(cfg.get("stats_tag"), str):
            ns.stats_tag = cfg["stats_tag"]
        if getattr(ns, "out", None) is None and isinstance(cfg.get("out"), str):
            ns.out = cfg["out"]


def main(argv: list[str] | None = None) -> int:
    global _DRY_RUN
    parser = build_parser()
    ns = parser.parse_args(argv)
    # Load config defaults (optional)
    cfg = load_trace_tools_config()
    _apply_config_defaults(ns, cfg)
    _DRY_RUN = bool(getattr(ns, "dry_run", False))
    return ns.func(ns)


if __name__ == "__main__":
    raise SystemExit(main())
