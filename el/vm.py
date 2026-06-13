from __future__ import annotations

from typing import Any, List
from pathlib import Path
import json
import sys
import time
import uuid
import shlex
import re
import os
import gzip

from .ir import Chunk, Op, Instr, FunctionValue
from .trace_predicate import compile_trace_predicate


class VMError(RuntimeError):
    pass


class VM:
    def __init__(
        self,
        trace: bool = False,
        trace_verbose: bool = False,
        trace_locals: bool = False,
        trace_upvalues: bool = False,
        trace_upvalues_names: bool = False,
        trace_repr_limit: int | None = None,
        trace_every: int | None = None,
        trace_every_ms: int | None = None,
        trace_labels: bool = False,
        trace_src: bool = False,
    trace_json: bool = False,
    trace_json_lite: bool = False,
        trace_out: str | None = None,
        trace_gzip: bool = False,
        trace_max_bytes: int | None = None,
        trace_rotate_keep: int | None = None,
        trace_rotate_interval: str | int | float | None = None,
        trace_filter: str | None = None,
        trace_tag: str | None = None,
        trace_json_filter: str | None = None,
        profile: bool = False,
        profile_json: bool = False,
        profile_topn: int | None = None,
        profile_out: str | None = None,
        profile_categories: bool = False,
        profile_export: str | None = None,
        profile_export_out: str | None = None,
        profile_min_pct: float | None = None,
        profile_min_count: int | None = None,
        profile_quiet_summary: bool = False,
        profile_sort: str | None = None,
        profile_order: str | None = None,
    ) -> None:
        self.stack: List[Any] = []
        self.globals: dict[str, Any] = {}
        # --- Debugger state (experimental, now interactive) ---
        # Feature parity with interpreter: pause on breakpoints/step/next, interactive text-mode prompts,
        # and JSON pause events for non-interactive tooling.
        self._dbg_enabled: bool = False
        # Breakpoints keyed by absolute file path -> mapping line -> optional condition string
        # Conditions are currently not evaluated by the VM (no symbol table to resolve names)
        # but are preserved for tooling/UI parity and emitted in JSON pause events.
        self._dbg_breaks: dict[str, dict[int, str | None]] = {}
        # Flat ordered list of (file,line,cond) for numbering (kept for parity and scripted mgmt)
        self._dbg_bp_list: list[tuple[str, int, str | None]] = []
        # Command queue for non-interactive control; supports: c (continue), s (step), n (next)
        self._dbg_cmd_queue: list[str] = []
        # Current stepping mode: None | 'step' | 'next'; next uses _dbg_next_depth threshold
        self._dbg_mode: str | None = None
        self._dbg_next_depth: int = 0
        # Emit JSON pause events to stderr when enabled (configured by CLI)
        self._dbg_json: bool = False
        self._dbg_json_verbose: bool = False
        # Optional: when emitting verbose JSON, include named locals/upvalues when available
        self._dbg_json_names: bool = False
        self._dbg_event_seq: int = 0
        # Internal one-shot to pause at program start
        self._dbg_pause_pending: bool = False
        # When delaying a breakpoint pause until after executing the current instruction,
        # stash event metadata here to emit on the next iteration.
        self._dbg_pending_ev: dict[str, Any] | None = None
        # Suppress immediate re-trigger of the same line breakpoint until we move to another site
        self._dbg_suppress_bp_site: tuple[str, int] | None = None
        # Watches: store expressions to include in JSON events (VM does not evaluate yet)
        self._dbg_watches: list[str] = []
        # Info messages to print at next pause (text mode) for scripted commands processed eagerly
        self._dbg_info_msgs: list[str] = []
        self.trace: bool = trace
        self.trace_verbose: bool = trace_verbose
        self.trace_locals: bool = trace_locals
        # Whether to include upvalues snapshot in verbose trace output
        self.trace_upvalues: bool = trace_upvalues
        # When printing upvalues, include names (name=value) when available
        self.trace_upvalues_names: bool = trace_upvalues_names
        # Max length of repr strings in trace (None disables truncation)
        self.trace_repr_limit: int | None = trace_repr_limit
        # Print every Nth instruction in trace (None means every instruction)
        self.trace_every: int | None = trace_every
        # Time-based sampling interval in milliseconds (None disables)
        self.trace_every_ms: int | None = trace_every_ms
        # Convert to nanoseconds for perf_counter_ns comparisons
        self._trace_every_ns: int | None = (int(trace_every_ms) * 1_000_000 if isinstance(trace_every_ms, int) and trace_every_ms >= 0 else None)
        # Include current label (if instruction address is a jump target)
        self.trace_labels: bool = trace_labels
        # Include source location (line, col) from Instr.loc when available
        self.trace_src: bool = trace_src
        # Optional JSONL trace and output-to-file
        self.trace_json: bool = trace_json
        # Lite JSON schema: omit heavy fields (stack/locals/upvalues) even in verbose mode
        self.trace_json_lite: bool = bool(trace_json_lite)
        self.trace_out: str | None = trace_out
        self._trace_fp = None  # lazy-opened in run
        # Optional gzip for trace files (only when writing to a file, not stdout)
        self.trace_gzip: bool = bool(trace_gzip)
        # Size-based rotation: maximum bytes per trace file before rotating; None disables
        try:
            self._trace_max_bytes: int | None = int(trace_max_bytes) if trace_max_bytes is not None else None
        except Exception:
            self._trace_max_bytes = None
        try:
            self._trace_rotate_keep: int = int(trace_rotate_keep) if trace_rotate_keep is not None else 5
        except Exception:
            self._trace_rotate_keep = 5
        # Track bytes written to current trace file for rotation
        self._trace_written_bytes: int = 0
        # Time-based rotation: optional interval in seconds; next boundary epoch
        self._trace_rotate_interval_s: int | None = None
        self._trace_next_rotate_epoch: float | None = None
        # Normalize to seconds if provided
        def _interval_to_seconds(v) -> int | None:
            if v is None:
                return None
            if isinstance(v, (int, float)):
                try:
                    return int(v) if int(v) > 0 else None
                except Exception:
                    return None
            s = str(v).strip().lower()
            if s in ("sec", "secs", "second", "seconds"):
                return 1
            if s in ("min", "mins", "minute", "minutes"):
                return 60
            if s in ("hour", "hours", "hr", "hrs"):
                return 60 * 60
            if s in ("day", "days"):
                return 24 * 60 * 60
            return None
        self._trace_rotate_interval_s = _interval_to_seconds(trace_rotate_interval)
        # Optional user-provided tag for trace correlation
        self.trace_tag: str | None = (str(trace_tag) if isinstance(trace_tag, str) and trace_tag.strip() else None)
        # Optional JSON field filter expression (applies only when emitting JSON)
        self._trace_json_filter_raw: str | None = (str(trace_json_filter).strip() if isinstance(trace_json_filter, str) and str(trace_json_filter).strip() else None)
        self._trace_json_filter_pred = compile_trace_predicate(self._trace_json_filter_raw)
        # Trace filter compiled constraints
        self._tf_ops: set[str] | None = None
        self._tf_op_prefixes: set[str] | None = None
        self._tf_ops_exclude: set[str] | None = None
        self._tf_op_prefixes_exclude: set[str] | None = None
        self._tf_op_regex: list[re.Pattern] | None = None
        self._tf_op_regex_exclude: list[re.Pattern] | None = None
        self._tf_ip_min: int | None = None
        self._tf_ip_max: int | None = None
        self._tf_ip_gt: int | None = None
        self._tf_ip_lt: int | None = None
        # Function/file name filters (case-insensitive), support exact and prefix wildcard ("*")
        self._tf_fn: set[str] | None = None
        self._tf_fn_prefixes: set[str] | None = None
        self._tf_fn_exclude: set[str] | None = None
        self._tf_fn_prefixes_exclude: set[str] | None = None
        self._tf_fn_regex: list[re.Pattern] | None = None
        self._tf_fn_regex_exclude: list[re.Pattern] | None = None
        self._tf_file: set[str] | None = None
        self._tf_file_prefixes: set[str] | None = None
        self._tf_file_exclude: set[str] | None = None
        self._tf_file_prefixes_exclude: set[str] | None = None
        self._tf_file_regex: list[re.Pattern] | None = None
        self._tf_file_regex_exclude: list[re.Pattern] | None = None
        self._tf_label_only: bool = False
        if isinstance(trace_filter, str) and trace_filter.strip():
            # Parse tokens with shlex to support quoted values containing spaces
            try:
                toks = shlex.split(trace_filter)
            except Exception:
                toks = trace_filter.strip().split()
            for tok in toks:
                # special token to include only label target instructions
                if tok.strip().lower() == 'label':
                    self._tf_label_only = True
                    continue
                if '=' not in tok and not tok.startswith('ip>') and not tok.startswith('ip<'):
                    continue
                # Helper: compile regex token of the form key~/pattern/flags or key!~/pattern/flags
                def _compile_regex(val: str) -> re.Pattern | None:
                    # Expect /pattern/flags with optional flags (e.g., i)
                    if not (val.startswith('/') and val.rfind('/') > 0):
                        return None
                    last = val.rfind('/')
                    pat = val[1:last]
                    flags_str = val[last+1:]
                    flags = 0
                    if 'i' in flags_str:
                        flags |= re.IGNORECASE
                    try:
                        return re.compile(pat, flags)
                    except Exception:
                        return None
                if tok.startswith('op='):
                    val = tok[3:]
                    ops_raw = [s.strip() for s in val.split(',') if s.strip()]
                    if ops_raw:
                        exact: set[str] = set()
                        prefixes: set[str] = set()
                        regexes: list[re.Pattern] = []
                        for ov in ops_raw:
                            if ov.startswith('/'):
                                pr = _compile_regex(ov)
                                if pr is not None:
                                    regexes.append(pr)
                                continue
                            u = ov.upper()
                            if '*' in u:
                                # support simple prefix wildcard like LOAD*
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes.add(pfx)
                            else:
                                exact.add(u)
                        if exact:
                            self._tf_ops = exact
                        if prefixes:
                            self._tf_op_prefixes = prefixes
                        if regexes:
                            self._tf_op_regex = (self._tf_op_regex or []) + regexes
                elif tok.startswith('op!='):
                    val = tok[4:]
                    ops_raw = [s.strip() for s in val.split(',') if s.strip()]
                    if ops_raw:
                        exact_ex: set[str] = set()
                        prefixes_ex: set[str] = set()
                        regexes_ex: list[re.Pattern] = []
                        for ov in ops_raw:
                            if ov.startswith('/'):
                                pr = _compile_regex(ov)
                                if pr is not None:
                                    regexes_ex.append(pr)
                                continue
                            u = ov.upper()
                            if '*' in u:
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes_ex.add(pfx)
                            else:
                                exact_ex.add(u)
                        if exact_ex:
                            self._tf_ops_exclude = exact_ex if self._tf_ops_exclude is None else (self._tf_ops_exclude.union(exact_ex))
                        if prefixes_ex:
                            self._tf_op_prefixes_exclude = prefixes_ex if self._tf_op_prefixes_exclude is None else (self._tf_op_prefixes_exclude.union(prefixes_ex))
                        if regexes_ex:
                            self._tf_op_regex_exclude = (self._tf_op_regex_exclude or []) + regexes_ex
                elif tok.startswith('ip>='):
                    try:
                        self._tf_ip_min = int(tok[4:])
                    except Exception:
                        pass
                elif tok.startswith('ip<='):
                    try:
                        self._tf_ip_max = int(tok[4:])
                    except Exception:
                        pass
                elif tok.startswith('ip>') and not tok.startswith('ip>='):
                    try:
                        self._tf_ip_gt = int(tok[3:])
                    except Exception:
                        pass
                elif tok.startswith('ip<') and not tok.startswith('ip<='):
                    try:
                        self._tf_ip_lt = int(tok[3:])
                    except Exception:
                        pass
                elif tok.startswith('fn='):
                    val = tok[3:]
                    vals = [s.strip() for s in val.split(',') if s.strip()]
                    if vals:
                        exact: set[str] = set()
                        prefixes: set[str] = set()
                        regexes: list[re.Pattern] = []
                        for v in vals:
                            if v.startswith('/'):
                                pr = _compile_regex(v)
                                if pr is not None:
                                    regexes.append(pr)
                                continue
                            u = v.upper()
                            if '*' in u:
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes.add(pfx)
                            else:
                                exact.add(u)
                        if exact:
                            self._tf_fn = exact if self._tf_fn is None else (self._tf_fn.union(exact))
                        if prefixes:
                            self._tf_fn_prefixes = prefixes if self._tf_fn_prefixes is None else (self._tf_fn_prefixes.union(prefixes))
                        if regexes:
                            self._tf_fn_regex = (self._tf_fn_regex or []) + regexes
                elif tok.startswith('fn!='):
                    val = tok[4:]
                    vals = [s.strip() for s in val.split(',') if s.strip()]
                    if vals:
                        exact: set[str] = set()
                        prefixes: set[str] = set()
                        regexes: list[re.Pattern] = []
                        for v in vals:
                            if v.startswith('/'):
                                pr = _compile_regex(v)
                                if pr is not None:
                                    regexes.append(pr)
                                continue
                            u = v.upper()
                            if '*' in u:
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes.add(pfx)
                            else:
                                exact.add(u)
                        if exact:
                            self._tf_fn_exclude = exact if self._tf_fn_exclude is None else (self._tf_fn_exclude.union(exact))
                        if prefixes:
                            self._tf_fn_prefixes_exclude = prefixes if self._tf_fn_prefixes_exclude is None else (self._tf_fn_prefixes_exclude.union(prefixes))
                        if regexes:
                            self._tf_fn_regex_exclude = (self._tf_fn_regex_exclude or []) + regexes
                elif tok.startswith('file='):
                    val = tok[5:]
                    vals = [s.strip() for s in val.split(',') if s.strip()]
                    if vals:
                        exact: set[str] = set()
                        prefixes: set[str] = set()
                        regexes: list[re.Pattern] = []
                        for v in vals:
                            if v.startswith('/'):
                                pr = _compile_regex(v)
                                if pr is not None:
                                    regexes.append(pr)
                                continue
                            u = v.upper()
                            if '*' in u:
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes.add(pfx)
                            else:
                                exact.add(u)
                        if exact:
                            self._tf_file = exact if self._tf_file is None else (self._tf_file.union(exact))
                        if prefixes:
                            self._tf_file_prefixes = prefixes if self._tf_file_prefixes is None else (self._tf_file_prefixes.union(prefixes))
                        if regexes:
                            self._tf_file_regex = (self._tf_file_regex or []) + regexes
                elif tok.startswith('file!='):
                    val = tok[6:]
                    vals = [s.strip() for s in val.split(',') if s.strip()]
                    if vals:
                        exact: set[str] = set()
                        prefixes: set[str] = set()
                        regexes: list[re.Pattern] = []
                        for v in vals:
                            if v.startswith('/'):
                                pr = _compile_regex(v)
                                if pr is not None:
                                    regexes.append(pr)
                                continue
                            u = v.upper()
                            if '*' in u:
                                pfx = u.split('*', 1)[0]
                                if pfx:
                                    prefixes.add(pfx)
                            else:
                                exact.add(u)
                        if exact:
                            self._tf_file_exclude = exact if self._tf_file_exclude is None else (self._tf_file_exclude.union(exact))
                        if prefixes:
                            self._tf_file_prefixes_exclude = prefixes if self._tf_file_prefixes_exclude is None else (self._tf_file_prefixes_exclude.union(prefixes))
                        if regexes:
                            self._tf_file_regex_exclude = (self._tf_file_regex_exclude or []) + regexes
        # Minimal opcode profiler (counts per opcode)
        self.profile: bool = profile
        self.profile_counts: dict[str, int] = {}
        self.profile_json: bool = profile_json
        self.profile_topn: int | None = profile_topn
        self.profile_out: str | None = profile_out
        self.profile_categories: bool = profile_categories
        self.profile_export: str | None = profile_export
        self.profile_export_out: str | None = profile_export_out
        self.profile_min_pct: float | None = (float(profile_min_pct) if profile_min_pct is not None else None)
        self.profile_min_count: int | None = (int(profile_min_count) if profile_min_count is not None else None)
        self.profile_quiet_summary: bool = bool(profile_quiet_summary)
        # Sorting controls for profile output
        self.profile_sort: str | None = (str(profile_sort).lower() if isinstance(profile_sort, str) and profile_sort else None)
        self.profile_order: str | None = (str(profile_order).lower() if isinstance(profile_order, str) and profile_order else None)
        # Minimal builtins registry
        self.builtins: dict[str, Any] = {
            'len': lambda x: len(x),
            'print': print,
            'range': range,
            'ord': ord,
            'chr': chr,
        }
        # Trace session metadata
        self.trace_schema_version: int = 1
        self.trace_run_id: str = uuid.uuid4().hex
        self._trace_start_perf_ns: int = time.perf_counter_ns()
        # Timestamp of last emitted trace record (ns since start); None => never emitted
        self._trace_last_emit_ns: int | None = None

    # Path normalizer used by debugger for file:line breakpoints
    def _dbg_norm_path(self, p: str) -> str:
        try:
            pn = str(os.path.abspath(p))
        except Exception:
            pn = str(p)
        # Optional normalization for JSON outputs
        try:
            mode = getattr(self, '_dbg_json_paths', None)
        except Exception:
            mode = None
        if mode == 'posix':
            try:
                # Convert backslashes to forward slashes for stable JSON across OSes
                return pn.replace('\\', '/')
            except Exception:
                return pn
        return pn

    # Debugger: enable and configure initial pause behavior
    def debug_enable(self, pause_at_start: bool = False) -> None:
        self._dbg_enabled = True
        self._dbg_pause_pending = bool(pause_at_start)
        # Reset stepping mode when enabling
        self._dbg_mode = None
        self._dbg_next_depth = 0
        if not hasattr(self, '_dbg_event_seq'):
            self._dbg_event_seq = 0  # type: ignore[assignment]

    # Debugger: set breakpoints as list of (file, line, cond?)
    def debug_set_breakpoints(self, bps: list[tuple[str, int, str | None]] | list[tuple[str, int]] ) -> None:
        bp_map: dict[str, dict[int, str | None]] = {}
        bp_list: list[tuple[str, int, str | None]] = []
        for t in bps:
            try:
                if len(t) >= 2:
                    f = t[0]
                    ln = int(t[1])
                else:
                    continue
            except Exception:
                continue
            cond: str | None = None
            try:
                if len(t) >= 3:
                    cond = t[2]  # type: ignore[index]
            except Exception:
                cond = None
            nf = self._dbg_norm_path(str(f))
            if nf not in bp_map:
                bp_map[nf] = {}
            bp_map[nf][ln] = cond
            bp_list.append((nf, ln, cond))
        self._dbg_breaks = bp_map
        self._dbg_bp_list = bp_list

    # Debugger: feed non-interactive commands (e.g., "c;n;c" or "s").
    # Supports minimal breakpoint management: bd N (delete by index), bc (clear all).
    def debug_feed_commands(self, commands: str) -> None:
        toks: list[str] = []
        try:
            import re as _re
            toks = [x.strip() for x in _re.split(r'[;,]+', str(commands)) if x and x.strip()]
        except Exception:
            for p in str(commands).replace(';', ',').split(','):
                p = p.strip()
                if p:
                    toks.append(p)
        # Maintain a simple queue; support watches and breakpoint mgmt commands
        for t in toks:
            tl = t.lower()
                # Defer 'b ' to pause-time handling where we know the default file context
            if tl.startswith('b '):
                self._dbg_cmd_queue.append(t)
                continue
            # Process breakpoint deletion/clear eagerly so state affects first pause;
            # also queue user-facing messages to print at next pause in text mode.
            if tl.startswith('bd '):
                # Defer to pause-time processing for parity with interpreter
                self._dbg_cmd_queue.append(t)
                continue
            if tl == 'bc':
                # Defer to pause-time processing for parity with interpreter
                self._dbg_cmd_queue.append(tl)
                continue
            # Watches: add/list/delete/clear — in non-interactive mode, we still queue list so it prints at pause
            if tl.startswith('w '):
                expr = t[2:].strip()
                if expr:
                    # Pre-add so the snapshot printed before processing commands includes it
                    if expr not in self._dbg_watches:
                        self._dbg_watches.append(expr)
                    # Also enqueue the command so text mode prints "added watch: ..." at pause time
                    self._dbg_cmd_queue.append(t)
                continue
            if tl == 'wl':
                # Queue to be handled at pause-time so the listing appears in text mode
                self._dbg_cmd_queue.append(tl)
                continue
            if tl.startswith('wd '):
                try:
                    idx_s = t[3:].strip()
                    idx = int(idx_s)
                    if 1 <= idx <= len(self._dbg_watches):
                        removed = self._dbg_watches.pop(idx - 1)
                        self._dbg_info_msgs.append(f"removed watch: {removed}")
                    else:
                        self._dbg_info_msgs.append("invalid watch index")
                except Exception:
                    self._dbg_info_msgs.append("usage: wd N")
                continue
            if tl == 'wc':
                self._dbg_watches.clear()
                self._dbg_info_msgs.append("cleared watches")
                continue
            elif tl in ('c', 'r', 'n', 's'):
                self._dbg_cmd_queue.append(tl)
            elif tl == 'bl':
                # enqueue listing request to be handled at next pause
                self._dbg_cmd_queue.append(tl)
            elif tl.startswith('p '):
                # Queue print expression to be evaluated at pause-time
                self._dbg_cmd_queue.append(t)
            elif tl in ('bt', 'where', 'stack', 'l', 'list', 'h', 'help', '?'):
                # Queue informational commands so they execute at pause
                self._dbg_cmd_queue.append(tl)
            else:
                # Queue unknown commands so the text-mode loop can report a helpful message
                self._dbg_cmd_queue.append(t)

    def run(self, chunk: Chunk) -> Any:
        stack = self.stack

        class Frame:
            __slots__ = ("chunk", "ip", "locals", "try_stack", "current_exc", "fn", "label_targets")
            chunk: Chunk
            ip: int
            locals: List[Any]
            try_stack: List[int]
            current_exc: Any
            fn: FunctionValue | None
            label_targets: set[int]
            def __init__(self, ch: Chunk):
                self.chunk = ch
                self.ip = 0
                # Explicitly type locals as List[Any] so Pylance accepts non-None values
                self.locals = [None] * ch.nlocals  # type: List[Any]
                self.try_stack = []
                self.current_exc = None
                self.fn = None
                # Precompute jump/handler targets for label awareness in traces
                t: set[int] = set()
                for ins in ch.code:
                    if ins.arg is None:
                        continue
                    if ins.op in (Op.JUMP, Op.JUMP_IF_FALSE, Op.FOR_ITER, Op.PUSH_TRY):
                        try:
                            t.add(int(ins.arg))
                        except Exception:
                            pass
                self.label_targets = t

        frames: List[Frame] = [Frame(chunk)]
        # Ensure a 'name' attribute exists on chunk for trace metadata (optional)
        try:
            if not hasattr(chunk, 'name'):
                setattr(chunk, 'name', None)
        except Exception:
            pass

        class Cell:
            """A heap cell to support writeable upvalues shared across frames."""
            __slots__ = ("value",)
            def __init__(self, value: Any):
                self.value = value

        class Closure:
            def __init__(self, fn: FunctionValue, upvalues: List[Any]):
                self.fn = fn
                self.upvalues = upvalues

        def pop() -> Any:
            if not stack:
                raise VMError("Stack underflow")
            return stack.pop()

        # Helper to compute the concrete base index for upvalues within a frame's locals
        # Ensures static type checkers see a definite int rather than Optional[int].
        def _upvalue_base(fn: FunctionValue) -> int:
            uvb = getattr(fn, 'upvalue_base', None)
            if isinstance(uvb, int):
                return uvb
            return fn.nparams + (1 if fn.vararg else 0) + (1 if fn.kwvar else 0)

        # Open trace output if requested
        if self.trace and self.trace_out:
            # Special-case '-' to mean stdout
            if self.trace_out == '-':
                self._trace_fp = None
            else:
                try:
                    if getattr(self, 'trace_gzip', False):
                        self._trace_fp = gzip.open(self.trace_out, 'wt', encoding='utf-8')  # type: ignore[assignment]
                    else:
                        self._trace_fp = open(self.trace_out, 'w', encoding='utf-8')
                except Exception:
                    self._trace_fp = None
            # Initialize time-based rotation boundary when enabled
            try:
                if self._trace_rotate_interval_s:
                    now = getattr(self, '_trace_now', time.time)()
                    iv = int(self._trace_rotate_interval_s)
                    base = int(now // iv) * iv
                    self._trace_next_rotate_epoch = float(base + iv)
            except Exception:
                self._trace_next_rotate_epoch = None

        try:
            steps = 0  # total executed instruction count for trace sampling
            while frames:
                fr = frames[-1]
                code: List[Instr] = fr.chunk.code
                if fr.ip >= len(code):
                    # Implicit return None at end of chunk
                    ret = None if not stack else pop()
                    frames.pop()
                    if not frames:
                        return ret
                    stack.append(ret)
                    continue
                ins = code[fr.ip]
                fr.ip += 1
                op = ins.op
                arg = ins.arg

                # --- Debugger pause check (pre-dispatch) ---
                if self._dbg_enabled:
                    # Determine current source location
                    cur_file = None
                    try:
                        if fr.fn is not None:
                            cur_file = getattr(fr.fn.chunk, 'name', None)
                    except Exception:
                        cur_file = None
                    if cur_file is None:
                        try:
                            cur_file = getattr(fr.chunk, 'name', None)
                        except Exception:
                            cur_file = None
                    # Fallback: some function chunks may not carry a file name; use module chunk name
                    if (not cur_file) and frames:
                        try:
                            mod_name = getattr(frames[0].chunk, 'name', None)
                        except Exception:
                            mod_name = None
                        if isinstance(mod_name, str) and mod_name:
                            cur_file = mod_name
                    if isinstance(cur_file, str) and cur_file:
                        cur_file = self._dbg_norm_path(cur_file) if hasattr(self, '_dbg_norm_path') else cur_file
                    cur_line = None
                    try:
                        if ins.loc is not None and isinstance(ins.loc, tuple) and len(ins.loc) >= 1:
                            cur_line = int(ins.loc[0])
                    except Exception:
                        cur_line = None

                    # Decide if we should pause: explicit pending, breakpoint hit (with optional condition), or step/next mode
                    reason: str | None = None
                    hit_bp = False
                    br_cond: str | None = None
                    cond_error: str | None = None
                    # If we moved off a previously suppressed site, clear suppression so future hits can pause again
                    try:
                        if self._dbg_suppress_bp_site is not None:
                            sf, sl = self._dbg_suppress_bp_site
                            if (sf != cur_file) or (not isinstance(cur_line, int)) or (sl != int(cur_line)):
                                self._dbg_suppress_bp_site = None
                    except Exception:
                        pass

                    # Helper: build a tiny interpreter Env from current VM frame to evaluate EL expressions
                    def _make_eval():
                        try:
                            from .interpreter import Interpreter as _I, Env as _Env  # type: ignore
                        except Exception:
                            return None, None
                        I = _I()
                        # Seed globals from VM globals on top of interpreter builtins (write into the real globals scope)
                        g = I.globals
                        try:
                            for k, v in (self.globals or {}).items():
                                try:
                                    g.define(k, v)
                                except Exception:
                                    pass
                        except Exception:
                            pass
                        # Use the interpreter's global env directly for evaluation to ensure
                        # module-level names are visible at the first pause.
                        loc = g
                        if fr.fn is not None:
                            # Parameters
                            try:
                                params = list(fr.fn.params or [f"p{i}" for i in range(fr.fn.nparams)])
                            except Exception:
                                params = [f"p{i}" for i in range(fr.fn.nparams)]
                            for i, name in enumerate(params):
                                if i < len(fr.locals):
                                    val = fr.locals[i]
                                    if 'Cell' in locals() and isinstance(val, Cell):  # type: ignore[name-defined]
                                        val = val.value
                                    try:
                                        loc.define(name, val)
                                    except Exception:
                                        pass
                            # vararg/kwvar
                            try:
                                vi = len(params)
                                if getattr(fr.fn, 'vararg', None):
                                    if vi < len(fr.locals):
                                        loc.define(fr.fn.vararg, fr.locals[vi])  # type: ignore[arg-type]
                                if getattr(fr.fn, 'kwvar', None):
                                    kvi = vi + (1 if getattr(fr.fn, 'vararg', None) else 0)
                                    if kvi < len(fr.locals):
                                        loc.define(fr.fn.kwvar, fr.locals[kvi])  # type: ignore[arg-type]
                            except Exception:
                                pass
                            # Upvalues (by name)
                            try:
                                if fr.fn.upvalue_names:
                                    # Compute base index consistent with runtime loader
                                    def _uvb(fn: FunctionValue) -> int:
                                        uvb = getattr(fn, 'upvalue_base', None)
                                        return int(uvb) if isinstance(uvb, int) else (fn.nparams + (1 if fn.vararg else 0) + (1 if fn.kwvar else 0))
                                    base = _uvb(fr.fn)
                                    for i, nm in enumerate(fr.fn.upvalue_names):
                                        idx = base + i
                                        if 0 <= idx < len(fr.locals):
                                            val2 = fr.locals[idx]
                                            if 'Cell' in locals() and isinstance(val2, Cell):  # type: ignore[name-defined]
                                                val2 = val2.value
                                            try:
                                                loc.define(nm, val2)
                                            except Exception:
                                                pass
                            except Exception:
                                pass
                        return I, loc
                    if self._dbg_pause_pending:
                        # Use any pending breakpoint metadata if available
                        if getattr(self, '_dbg_pending_ev', None):
                            pend = self._dbg_pending_ev  # type: ignore[assignment]
                            reason = str(pend.get('reason', 'breakpoint'))
                            # Override current file/line with stored values
                            try:
                                cur_file = pend.get('file', cur_file)
                                cur_line = pend.get('line', cur_line)
                            except Exception:
                                pass
                            # Rehydrate breakpoint context
                            hit_bp = bool(pend.get('hit_bp', True))
                            br_cond = pend.get('cond')  # type: ignore[assignment]
                            cond_error = pend.get('cond_error')  # type: ignore[assignment]
                            # Clear pending
                            self._dbg_pending_ev = None
                        else:
                            reason = 'pause'
                        self._dbg_pause_pending = False
                    # Breakpoint hit when file/line match, with optional condition evaluation
                    if reason is None and isinstance(cur_file, str) and isinstance(cur_line, int):
                        line_map = self._dbg_breaks.get(cur_file)
                        if line_map and (cur_line in line_map):
                            # If this site is currently suppressed (we just continued from here), skip triggering
                            try:
                                if self._dbg_suppress_bp_site is not None and isinstance(cur_file, str) and isinstance(cur_line, int):
                                    sf, sl = self._dbg_suppress_bp_site
                                    if sf == cur_file and sl == int(cur_line):
                                        # Do not treat as a breakpoint on this iteration
                                        line_map = None
                            except Exception:
                                pass
                        if line_map and (cur_line in line_map):
                            # Tentatively a breakpoint; evaluate condition if present
                            hit_bp = True
                            try:
                                br_cond = line_map.get(cur_line)  # type: ignore[assignment]
                            except Exception:
                                br_cond = None
                            if br_cond is not None and str(br_cond).strip():
                                I, env = _make_eval()
                                if I is not None and env is not None:
                                    try:
                                        val = I._eval_in_env(str(br_cond), env)  # type: ignore[attr-defined]
                                        if not bool(val):
                                            # Condition false -> do not pause
                                            hit_bp = False
                                        else:
                                            reason = 'breakpoint'
                                    except Exception as _e:
                                        # On error, ignore condition and pause; record error message
                                        cond_error = str(_e)
                                        reason = 'breakpoint'
                                else:
                                    # If we cannot build eval env, treat as unconditional
                                    reason = 'breakpoint'
                            else:
                                # No condition -> unconditional breakpoint
                                reason = 'breakpoint'
                            # Breakpoint pauses are delayed until after executing the current
                            # instruction to ensure state (e.g., globals) is visible.
                            if reason == 'breakpoint':
                                # Suppress re-triggering the same site until we move to a different line/file
                                try:
                                    if isinstance(cur_file, str) and isinstance(cur_line, int):
                                        self._dbg_suppress_bp_site = (cur_file, int(cur_line))
                                except Exception:
                                    pass
                                try:
                                    self._dbg_pending_ev = {
                                        'file': cur_file,
                                        'line': cur_line,
                                        'reason': 'breakpoint',
                                        'hit_bp': True,
                                        'cond': br_cond,
                                        'cond_error': cond_error,
                                    }
                                except Exception:
                                    self._dbg_pending_ev = {'reason': 'breakpoint'}
                                # Schedule a pause on the next iteration and skip emitting now
                                self._dbg_pause_pending = True
                                reason = None
                    # Stepping
                    if reason is None and self._dbg_mode == 'step':
                        # Pause when we actually move beyond the starting site (line changes)
                        # or when depth increases (step into). Avoid immediate re-pause when
                        # starting or current line is unknown.
                        try:
                            st_file = getattr(self, '_dbg_start_file', None)
                            st_line = getattr(self, '_dbg_start_line', None)
                            st_depth = getattr(self, '_dbg_start_depth', None)
                        except Exception:
                            st_file, st_line, st_depth = None, None, None
                        # Determine if we have moved positionally (line change) only when both lines are known
                        pos_moved = False
                        try:
                            if (st_file == cur_file) and isinstance(st_line, int) and isinstance(cur_line, int):
                                pos_moved = (cur_line != st_line)
                        except Exception:
                            pos_moved = False
                        # If we've stepped into a callee (depth increased), pause immediately; otherwise pause on line movement
                        if isinstance(st_depth, int) and len(frames) > st_depth:
                            reason = 'step'
                        elif pos_moved:
                            reason = 'step'
                    if reason is None and self._dbg_mode == 'next':
                        # Pause when we are back to starting depth; do not pause inside callees; also avoid same-site immediate re-pause
                        try:
                            nd = int(self._dbg_next_depth)
                        except Exception:
                            nd = len(frames)
                        if len(frames) < nd:
                            reason = 'next'
                        elif len(frames) == nd:
                            try:
                                st_file = getattr(self, '_dbg_start_file', None)
                                st_line = getattr(self, '_dbg_start_line', None)
                            except Exception:
                                st_file, st_line = None, None
                            same_site = False
                            try:
                                same_site = (st_file == cur_file) and (isinstance(st_line, int) and st_line == cur_line)
                            except Exception:
                                same_site = False
                            if not same_site:
                                reason = 'next'
                    if reason is not None:
                        # Emit JSON pause event to stderr when requested
                        if self._dbg_json:
                            try:
                                # Apply any queued breakpoint mgmt commands BEFORE emitting so bd/bc take effect
                                # Determine current file for relative specs
                                cur_file_ctx = None
                                try:
                                    if fr.fn is not None:
                                        cur_file_ctx = getattr(fr.fn.chunk, 'name', None)
                                except Exception:
                                    cur_file_ctx = None
                                if cur_file_ctx is None:
                                    try:
                                        cur_file_ctx = getattr(fr.chunk, 'name', None)
                                    except Exception:
                                        cur_file_ctx = None
                                if (not cur_file_ctx) and frames:
                                    try:
                                        mod_name = getattr(frames[0].chunk, 'name', None)
                                    except Exception:
                                        mod_name = None
                                    if isinstance(mod_name, str) and mod_name:
                                        cur_file_ctx = mod_name
                                if isinstance(cur_file_ctx, str) and cur_file_ctx:
                                    cur_file_ctx = self._dbg_norm_path(cur_file_ctx) if hasattr(self, '_dbg_norm_path') else cur_file_ctx
                                deleted_triggering = False
                                if self._dbg_cmd_queue:
                                    remaining_pre: list[str] = []
                                    for _cmd in self._dbg_cmd_queue:
                                        lowc = str(_cmd).strip().lower()
                                        if lowc.startswith('b '):
                                            try:
                                                spec = str(_cmd)[2:].strip()
                                                cond_str = None
                                                if '?' in spec:
                                                    spec, cond_str = spec.split('?', 1)
                                                    cond_str = cond_str.strip() or None
                                                if ':' in spec:
                                                    fpart, ln = spec.rsplit(':', 1)
                                                    fpart = fpart.strip()
                                                    line_val = int(ln.strip())
                                                    if not fpart:
                                                        fpart = str(cur_file_ctx or '')
                                                else:
                                                    line_val = int(spec.strip())
                                                    fpart = str(cur_file_ctx or '')
                                                if fpart:
                                                    nf = self._dbg_norm_path(fpart)
                                                    m = self._dbg_breaks.get(nf)
                                                    if m is None:
                                                        m = {}
                                                        self._dbg_breaks[nf] = m
                                                    m[line_val] = cond_str
                                                    if (nf, line_val, cond_str) not in self._dbg_bp_list:
                                                        replaced = False
                                                        for i, (bf, bln, _c) in enumerate(self._dbg_bp_list):
                                                            if bf == nf and bln == line_val:
                                                                self._dbg_bp_list[i] = (nf, line_val, cond_str)
                                                                replaced = True
                                                                break
                                                        if not replaced:
                                                            self._dbg_bp_list.append((nf, line_val, cond_str))
                                            except Exception:
                                                pass
                                        elif lowc.startswith('bd '):
                                            try:
                                                idx_s = str(_cmd)[3:].strip()
                                                idx = int(idx_s)
                                                if 1 <= idx <= len(self._dbg_bp_list):
                                                    bf, bln, _ = self._dbg_bp_list.pop(idx - 1)
                                                    m = self._dbg_breaks.get(bf)
                                                    if m is not None:
                                                        try:
                                                            m.pop(bln, None)
                                                        except Exception:
                                                            pass
                                                        if not m:
                                                            self._dbg_breaks.pop(bf, None)
                                                    # If the deleted breakpoint matches the triggering site, mark for skip
                                                    try:
                                                        if isinstance(cur_file, str) and isinstance(cur_line, int):
                                                            if (self._dbg_norm_path(bf) == cur_file) and (int(bln) == int(cur_line)):
                                                                deleted_triggering = True
                                                    except Exception:
                                                        pass
                                                else:
                                                    pass
                                            except Exception:
                                                pass
                                        elif lowc == 'bc':
                                            try:
                                                self._dbg_bp_list.clear()
                                                self._dbg_breaks.clear()
                                            except Exception:
                                                pass
                                        else:
                                            remaining_pre.append(_cmd)
                                    self._dbg_cmd_queue = remaining_pre
                                # If the triggering breakpoint was deleted via 'bd N', skip emitting this pause
                                skip_emit = bool(deleted_triggering)
                                # Peek the next queued command to include optional listings
                                next_cmd = None
                                try:
                                    if self._dbg_cmd_queue:
                                        next_cmd = str(self._dbg_cmd_queue[0]).strip().lower()
                                except Exception:
                                    next_cmd = None
                                # Normalize current file path for JSON based on mode
                                _cur_file_out = str(cur_file) if cur_file is not None else ''
                                try:
                                    _cur_file_out = self._dbg_norm_path(_cur_file_out)
                                except Exception:
                                    pass
                                if not skip_emit:
                                    dbg_rec: dict[str, Any] = {
                                    'event': 'pause',
                                    'seq': int(self._dbg_event_seq),
                                    'file': _cur_file_out,
                                    'line': int(cur_line) if cur_line is not None else 0,
                                    'function': (getattr(fr.fn, 'name', None) if fr.fn is not None else '<module>') or '<module>',
                                    'reason': reason,
                                    'engine': 'vm',
                                    'schema_version': 1,
                                }
                                if (not skip_emit) and self._dbg_json_verbose:
                                    # Frames with best-effort file and line
                                    frames_json: list[dict[str, Any]] = []
                                    for f in frames:
                                        f_file = None
                                        try:
                                            if f.fn is not None:
                                                f_file = getattr(f.fn.chunk, 'name', None)
                                        except Exception:
                                            f_file = None
                                        if f_file is None:
                                            try:
                                                f_file = getattr(f.chunk, 'name', None)
                                            except Exception:
                                                f_file = None
                                        if isinstance(f_file, str) and f_file:
                                            f_file = self._dbg_norm_path(f_file) if hasattr(self, '_dbg_norm_path') else f_file
                                        f_line = 0
                                        try:
                                            ip_now = max(0, int(f.ip) - 1)
                                            if 0 <= ip_now < len(f.chunk.code):
                                                loc = f.chunk.code[ip_now].loc
                                                if loc is not None and len(loc) >= 1:
                                                    f_line = int(loc[0])
                                        except Exception:
                                            pass
                                        frames_json.append({
                                            'function': (getattr(f.fn, 'name', None) if f.fn is not None else '<module>') or '<module>',
                                            'line': f_line,
                                            'file': str(f_file) if f_file is not None else '',
                                        })
                                    dbg_rec['frames'] = frames_json
                                    # Locals: expose either a slots snapshot or named mapping when enabled
                                    try:
                                        # Helper: ensure values are JSON-serializable; fallback to repr for complex objects
                                        def _json_safe(v: Any) -> Any:
                                            try:
                                                if v is None or isinstance(v, (bool, int, float, str)):
                                                    return v
                                                # simple containers: best-effort convert elements
                                                if isinstance(v, (list, tuple)):
                                                    return [ _json_safe(x) for x in v ]
                                                if isinstance(v, dict):
                                                    return { str(_json_safe(k)): _json_safe(val) for k, val in v.items() }
                                            except Exception:
                                                pass
                                            try:
                                                return repr(v)
                                            except Exception:
                                                return '<unrepr>'
                                        if getattr(self, '_dbg_json_names', False) and fr.fn is not None:
                                            locs: dict[str, Any] = {}
                                            # Parameters
                                            try:
                                                params = list(fr.fn.params or [f"p{i}" for i in range(fr.fn.nparams)])
                                            except Exception:
                                                params = [f"p{i}" for i in range(fr.fn.nparams)]
                                            for i, name in enumerate(params):
                                                if i < len(fr.locals):
                                                    v = fr.locals[i]
                                                    try:
                                                        # Unwrap cell-like upvalue container if present
                                                        if hasattr(v, 'value') and type(v).__name__ == 'Cell':
                                                            v = v.value
                                                    except Exception:
                                                        pass
                                                    locs[name] = _json_safe(v)
                                            # vararg and kwvar have dedicated local slots after params
                                            try:
                                                vi = len(params)
                                                if getattr(fr.fn, 'vararg', None) and vi < len(fr.locals):
                                                    locs[fr.fn.vararg] = _json_safe(fr.locals[vi])  # type: ignore[index]
                                                if getattr(fr.fn, 'kwvar', None):
                                                    kvi = vi + (1 if getattr(fr.fn, 'vararg', None) else 0)
                                                    if kvi < len(fr.locals):
                                                        locs[fr.fn.kwvar] = _json_safe(fr.locals[kvi])  # type: ignore[index]
                                            except Exception:
                                                pass
                                            # Upvalues by name using effective base
                                            try:
                                                if fr.fn.upvalue_names:
                                                    uvb = getattr(fr.fn, 'upvalue_base', None)
                                                    if not isinstance(uvb, int):
                                                        uvb = fr.fn.nparams + (1 if fr.fn.vararg else 0) + (1 if fr.fn.kwvar else 0)
                                                    for i, nm in enumerate(fr.fn.upvalue_names):
                                                        idx = uvb + i
                                                        if 0 <= idx < len(fr.locals):
                                                            vv = fr.locals[idx]
                                                            try:
                                                                if hasattr(vv, 'value') and type(vv).__name__ == 'Cell':
                                                                    vv = vv.value
                                                            except Exception:
                                                                pass
                                                            locs[nm] = _json_safe(vv)
                                            except Exception:
                                                pass
                                            dbg_rec['locals'] = locs
                                            # Provide a small hint to integrators about locals naming and scope
                                            try:
                                                dbg_rec['locals_meta'] = {
                                                    'names': True,
                                                    'includes_upvalues': bool(fr.fn.upvalue_names),
                                                    'scope': 'function',
                                                }
                                            except Exception:
                                                pass
                                        else:
                                            # Fallback compact representation
                                            dbg_rec['locals'] = {'slots': repr(fr.locals)}
                                            try:
                                                dbg_rec['locals_meta'] = {
                                                    'names': False,
                                                    'includes_upvalues': False,
                                                    'scope': 'module' if fr.fn is None else 'function',
                                                }
                                            except Exception:
                                                pass
                                    except Exception:
                                        dbg_rec['locals'] = {}
                                # Include condition string when pausing on a breakpoint
                                if (not skip_emit) and hit_bp and br_cond is not None:
                                    dbg_rec['condition'] = br_cond
                                    if cond_error is not None:
                                        dbg_rec['condition_error'] = cond_error
                                # Include watches and evaluate them against current environment
                                if (not skip_emit) and getattr(self, '_dbg_watches', None):
                                    watches_json: list[dict[str, Any]] = []
                                    I2 = None
                                    env2 = None
                                    try:
                                        I2, env2 = _make_eval()
                                    except Exception:
                                        I2, env2 = None, None
                                    for wexpr in self._dbg_watches:
                                        entry = {'expr': wexpr}
                                        if I2 is not None and env2 is not None:
                                            try:
                                                valw = I2._eval_in_env(wexpr, env2)  # type: ignore[attr-defined]
                                                # Reuse _json_safe from above by redefining a lightweight local if needed
                                                def _json_safe_w(v: Any) -> Any:
                                                    try:
                                                        if v is None or isinstance(v, (bool, int, float, str)):
                                                            return v
                                                        if isinstance(v, (list, tuple)):
                                                            return [ _json_safe_w(x) for x in v ]
                                                        if isinstance(v, dict):
                                                            return { str(_json_safe_w(k)): _json_safe_w(val) for k, val in v.items() }
                                                    except Exception:
                                                        pass
                                                    try:
                                                        return repr(v)
                                                    except Exception:
                                                        return '<unrepr>'
                                                entry['value'] = _json_safe_w(valw)
                                            except Exception as _we:
                                                entry['error'] = str(_we)
                                        watches_json.append(entry)
                                    dbg_rec['watches'] = watches_json
                                # Optional: breakpoint listing when 'bl' is the next command
                                if (not skip_emit) and next_cmd == 'bl':
                                    try:
                                        bp_json: list[dict[str, Any]] = []
                                        for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, start=1):
                                            try:
                                                bf_out = self._dbg_norm_path(bf)
                                            except Exception:
                                                bf_out = bf
                                            bp_json.append({
                                                'index': i,
                                                'file': bf_out,
                                                'line': bln,
                                                'condition': bcond,
                                            })
                                        dbg_rec['breakpoints'] = bp_json
                                    except Exception:
                                        pass
                                if not skip_emit:
                                    try:
                                        _line = json.dumps(dbg_rec, ensure_ascii=False)
                                        sys.stderr.write(_line + "\n")
                                        # Optional tee to file if configured
                                        try:
                                            _out_path = getattr(self, '_dbg_json_out', None)
                                        except Exception:
                                            _out_path = None
                                        if isinstance(_out_path, str) and _out_path:
                                            try:
                                                with open(_out_path, 'a', encoding='utf-8') as _fp:
                                                    _fp.write(_line + "\n")
                                            except Exception:
                                                pass
                                        self._dbg_event_seq += 1
                                    except Exception:
                                        pass
                                # In JSON mode, optionally wait for a line of commands from stdin (TTY-only) before processing queue
                                try:
                                    if self._dbg_json and getattr(self, '_dbg_json_wait_stdin', False):
                                        # Only wait when both stdin and stderr are TTYs to avoid blocking under CI/capture
                                        _stdin = getattr(sys, 'stdin', None)
                                        _stderr = getattr(sys, 'stderr', None)
                                        stdin_tty = False
                                        stderr_tty = False
                                        try:
                                            stdin_tty = bool(_stdin.isatty()) if _stdin is not None else False
                                        except Exception:
                                            stdin_tty = False
                                        try:
                                            stderr_tty = bool(_stderr.isatty()) if _stderr is not None else False
                                        except Exception:
                                            stderr_tty = False
                                        if (stdin_tty and stderr_tty) and (not self._dbg_cmd_queue):
                                            try:
                                                line = input()
                                            except Exception:
                                                line = ''
                                            if isinstance(line, str) and line.strip():
                                                try:
                                                    self.debug_feed_commands(line)
                                                except Exception:
                                                    pass
                                except Exception:
                                    pass
                                # In JSON mode, process queued 'b ' commands (add breakpoints) so they take effect before resuming
                                try:
                                    if self._dbg_json and self._dbg_cmd_queue:
                                        # Determine current file context for relative breakpoint specs
                                        cur_file_ctx = None
                                        try:
                                            if fr.fn is not None:
                                                cur_file_ctx = getattr(fr.fn.chunk, 'name', None)
                                        except Exception:
                                            cur_file_ctx = None
                                        if cur_file_ctx is None:
                                            try:
                                                cur_file_ctx = getattr(fr.chunk, 'name', None)
                                            except Exception:
                                                cur_file_ctx = None
                                        if (not cur_file_ctx) and frames:
                                            try:
                                                mod_name = getattr(frames[0].chunk, 'name', None)
                                            except Exception:
                                                mod_name = None
                                            if isinstance(mod_name, str) and mod_name:
                                                cur_file_ctx = mod_name
                                        # Normalize once we have a path
                                        if isinstance(cur_file_ctx, str) and cur_file_ctx:
                                            cur_file_ctx = self._dbg_norm_path(cur_file_ctx) if hasattr(self, '_dbg_norm_path') else cur_file_ctx
                                        # Apply any queued breakpoint mgmt commands now: add (b), delete (bd), clear (bc)
                                        remaining: list[str] = []
                                        for _cmd in self._dbg_cmd_queue:
                                            lowc = str(_cmd).strip().lower()
                                            if lowc.startswith('b '):
                                                try:
                                                    spec = str(_cmd)[2:].strip()
                                                    cond_str = None
                                                    if '?' in spec:
                                                        spec, cond_str = spec.split('?', 1)
                                                        cond_str = cond_str.strip() or None
                                                    if ':' in spec:
                                                        fpart, ln = spec.rsplit(':', 1)
                                                        fpart = fpart.strip()
                                                        line_val = int(ln.strip())
                                                        if not fpart:
                                                            fpart = str(cur_file_ctx or '')
                                                    else:
                                                        line_val = int(spec.strip())
                                                        fpart = str(cur_file_ctx or '')
                                                    if fpart:
                                                        nf = self._dbg_norm_path(fpart)
                                                        m = self._dbg_breaks.get(nf)
                                                        if m is None:
                                                            m = {}
                                                            self._dbg_breaks[nf] = m
                                                        m[line_val] = cond_str
                                                        # Sync list view for numbering
                                                        if (nf, line_val, cond_str) not in self._dbg_bp_list:
                                                            replaced = False
                                                            for i, (bf, bln, _c) in enumerate(self._dbg_bp_list):
                                                                if bf == nf and bln == line_val:
                                                                    self._dbg_bp_list[i] = (nf, line_val, cond_str)
                                                                    replaced = True
                                                                    break
                                                            if not replaced:
                                                                self._dbg_bp_list.append((nf, line_val, cond_str))
                                                except Exception:
                                                    # ignore invalid specs in JSON mode
                                                    pass
                                            elif lowc.startswith('bd '):
                                                try:
                                                    idx_s = str(_cmd)[3:].strip()
                                                    idx = int(idx_s)
                                                    if 1 <= idx <= len(self._dbg_bp_list):
                                                        bf, bln, _ = self._dbg_bp_list.pop(idx - 1)
                                                        m = self._dbg_breaks.get(bf)
                                                        if m is not None:
                                                            try:
                                                                m.pop(bln, None)
                                                            except Exception:
                                                                pass
                                                            if not m:
                                                                self._dbg_breaks.pop(bf, None)
                                                    else:
                                                        # ignore invalid index in JSON mode
                                                        pass
                                                except Exception:
                                                    # ignore parse errors in JSON mode
                                                    pass
                                            elif lowc == 'bc':
                                                try:
                                                    self._dbg_bp_list.clear()
                                                    self._dbg_breaks.clear()
                                                except Exception:
                                                    pass
                                            else:
                                                remaining.append(_cmd)
                                        self._dbg_cmd_queue = remaining
                                        # Apply at most one control command ('s','n','c','bl', etc.) so remaining ones are used on subsequent pauses
                                        if self._dbg_cmd_queue:
                                            head = str(self._dbg_cmd_queue.pop(0)).strip().lower()
                                            if head in ('s', 'step'):
                                                self._dbg_mode = 'step'
                                                try:
                                                    self._dbg_start_file = cur_file
                                                    self._dbg_start_line = int(cur_line) if cur_line is not None else None
                                                    self._dbg_start_depth = len(frames)
                                                except Exception:
                                                    pass
                                            elif head in ('n', 'next'):
                                                self._dbg_mode = 'next'
                                                self._dbg_next_depth = len(frames)
                                                try:
                                                    self._dbg_start_file = cur_file
                                                    self._dbg_start_line = int(cur_line) if cur_line is not None else None
                                                    self._dbg_start_depth = len(frames)
                                                except Exception:
                                                    pass
                                            elif head in ('c', 'r', 'cont', 'continue'):
                                                self._dbg_mode = None
                                                try:
                                                    self._dbg_start_file = None
                                                    self._dbg_start_line = None
                                                    self._dbg_start_depth = None
                                                except Exception:
                                                    pass
                                            else:
                                                # Non-control commands (bl, wl, p, unknown) are ignored here in JSON mode
                                                pass
                                except Exception:
                                    pass
                            except Exception:
                                pass
                        processed_interactive = False
                        # Interactive text-mode debugger when JSON is disabled
                        if not self._dbg_json:
                            try:
                                # Render a short prompt with current location and line excerpt
                                fn_display = (getattr(fr.fn, 'name', None) if fr.fn is not None else '<module>') or '<module>'
                                file_display = str(cur_file) if cur_file is not None else ''
                                src_line = ''
                                try:
                                    if cur_file and cur_line:
                                        with open(cur_file, 'r', encoding='utf-8') as _f:
                                            lines = _f.readlines()
                                        if 1 <= int(cur_line) <= len(lines):
                                            src_line = lines[int(cur_line) - 1].rstrip()
                                except Exception:
                                    src_line = ''
                                sys.stderr.write(f"[DBG] {Path(file_display).name}:{int(cur_line) if cur_line else 0} in {fn_display}\n")
                                if src_line:
                                    sys.stderr.write(f"> {src_line}\n")
                                # Print any queued informational messages (from scripted commands processed earlier)
                                try:
                                    if getattr(self, '_dbg_info_msgs', None):
                                        for m in self._dbg_info_msgs:
                                            sys.stderr.write(m + "\n")
                                except Exception:
                                    pass
                                finally:
                                    try:
                                        self._dbg_info_msgs.clear()
                                    except Exception:
                                        pass
                                # Optional breakpoint list if next command is 'bl'
                                try:
                                    next_cmd_txt = None
                                    if self._dbg_cmd_queue:
                                        next_cmd_txt = str(self._dbg_cmd_queue[0]).strip().lower()
                                    if next_cmd_txt == 'bl':
                                        if not self._dbg_bp_list:
                                            sys.stderr.write("<no breakpoints>\n")
                                        else:
                                            for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                                                cond_s = f"?{bcond}" if bcond else ""
                                                sys.stderr.write(f"  {i}: {Path(bf).name}:{bln}{cond_s}\n")
                                except Exception:
                                    pass
                                # Show watches snapshot
                                if getattr(self, '_dbg_watches', None):
                                    try:
                                        I2, env2 = _make_eval()
                                    except Exception:
                                        I2, env2 = None, None
                                    for wexpr in list(self._dbg_watches):
                                        try:
                                            if I2 is not None and env2 is not None:
                                                valw = I2._eval_in_env(wexpr, env2)  # type: ignore[attr-defined]
                                                sys.stderr.write(f"  watch {wexpr} => {valw}\n")
                                            else:
                                                sys.stderr.write(f"  watch {wexpr} => <unavailable>\n")
                                        except Exception as _we:
                                            sys.stderr.write(f"  watch {wexpr} => <error: {_we}>\n")
                                # Interactive command loop
                                while True:
                                    # Pull next queued command if available; otherwise prompt (or default to 'c')
                                    if self._dbg_cmd_queue:
                                        try:
                                            cmd_txt = self._dbg_cmd_queue.pop(0)
                                        except Exception:
                                            cmd_txt = 'c'
                                    else:
                                        try:
                                            # If either stdin or stderr is not a TTY (e.g., running under pytest with captured output),
                                            # avoid blocking on input and default to continue.
                                            _stdin = getattr(sys, 'stdin', None)
                                            _stderr = getattr(sys, 'stderr', None)
                                            stdin_tty = False
                                            stderr_tty = False
                                            try:
                                                stdin_tty = bool(_stdin.isatty()) if _stdin is not None else False
                                            except Exception:
                                                stdin_tty = False
                                            try:
                                                stderr_tty = bool(_stderr.isatty()) if _stderr is not None else False
                                            except Exception:
                                                stderr_tty = False
                                            if not (stdin_tty and stderr_tty):
                                                cmd_txt = 'c'
                                            else:
                                                sys.stderr.write("(c=cont, n=next, s=step, bt=stack, l=list, p expr, w expr, b spec, bl, bd N, bc, wl, wd N, wc, help)\n")
                                                cmd_txt = input("dbg> ").strip()
                                        except Exception:
                                            cmd_txt = 'c'
                                    low = (cmd_txt.lower() if isinstance(cmd_txt, str) else 'c')
                                    if low in ('c', 'cont', 'continue'):
                                        self._dbg_mode = None
                                        try:
                                            self._dbg_start_file = None
                                            self._dbg_start_line = None
                                            self._dbg_start_depth = None
                                            # Do not clear suppression here; it will be cleared when we move to another site
                                        except Exception:
                                            pass
                                        processed_interactive = True
                                        break
                                    if low in ('n', 'next'):
                                        self._dbg_mode = 'next'
                                        self._dbg_next_depth = len(frames)
                                        try:
                                            self._dbg_start_file = cur_file
                                            self._dbg_start_line = int(cur_line) if cur_line is not None else None
                                            self._dbg_start_depth = len(frames)
                                        except Exception:
                                            pass
                                        processed_interactive = True
                                        break
                                    if low in ('s', 'step'):
                                        self._dbg_mode = 'step'
                                        try:
                                            self._dbg_start_file = cur_file
                                            self._dbg_start_line = int(cur_line) if cur_line is not None else None
                                            self._dbg_start_depth = len(frames)
                                        except Exception:
                                            pass
                                        processed_interactive = True
                                        break
                                    if low in ('bt', 'where', 'stack'):
                                        # Print a simple stack backtrace (top is current frame)
                                        try:
                                            if not frames:
                                                sys.stderr.write("<no stack>\n")
                                            else:
                                                for f in reversed(frames):
                                                    # Derive file/line for frame
                                                    f_file = None
                                                    try:
                                                        if f.fn is not None:
                                                            f_file = getattr(f.fn.chunk, 'name', None)
                                                    except Exception:
                                                        f_file = None
                                                    if f_file is None:
                                                        try:
                                                            f_file = getattr(f.chunk, 'name', None)
                                                        except Exception:
                                                            f_file = None
                                                    if isinstance(f_file, str) and f_file:
                                                        f_file = self._dbg_norm_path(f_file) if hasattr(self, '_dbg_norm_path') else f_file
                                                    f_line = 0
                                                    try:
                                                        ip_now = max(0, int(f.ip) - 1)
                                                        if 0 <= ip_now < len(f.chunk.code):
                                                            loc = f.chunk.code[ip_now].loc
                                                            if loc is not None and len(loc) >= 1:
                                                                f_line = int(loc[0])
                                                    except Exception:
                                                        pass
                                                    fname = (getattr(f.fn, 'name', None) if f.fn is not None else '<module>') or '<module>'
                                                    sys.stderr.write(f"  at {Path(str(f_file) if f_file else '').name}:{f_line} in {fname}\n")
                                        except Exception:
                                            pass
                                        continue
                                    if low in ('l', 'list'):
                                        # Print a few context lines around current location
                                        try:
                                            if cur_file and cur_line:
                                                with open(cur_file, 'r', encoding='utf-8') as _f:
                                                    _lines = _f.readlines()
                                                start = max(1, int(cur_line) - 2)
                                                end = min(len(_lines), int(cur_line) + 2)
                                                for i in range(start, end + 1):
                                                    prefix = '->' if i == int(cur_line) else '  '
                                                    sys.stderr.write(f"{prefix} {i:4d} | {_lines[i-1].rstrip()}\n")
                                        except Exception:
                                            pass
                                        continue
                                    if isinstance(cmd_txt, str) and low.startswith('p '):
                                        expr = cmd_txt[2:].strip()
                                        if expr:
                                            try:
                                                I3, env3 = _make_eval()
                                            except Exception:
                                                I3, env3 = None, None
                                            try:
                                                if I3 is not None and env3 is not None:
                                                    val = I3._eval_in_env(expr, env3)  # type: ignore[attr-defined]
                                                    sys.stderr.write(str(val) + "\n")
                                                else:
                                                    sys.stderr.write("<unavailable>\n")
                                            except Exception as _e:
                                                sys.stderr.write(f"<error: {_e}>\n")
                                        continue
                                    if isinstance(cmd_txt, str) and low.startswith('w '):
                                        expr = cmd_txt[2:].strip()
                                        if expr:
                                            # Avoid duplicates when already pre-added via debug_feed_commands
                                            if expr not in self._dbg_watches:
                                                self._dbg_watches.append(expr)
                                            sys.stderr.write(f"added watch: {expr}\n")
                                        continue
                                    if low == 'wl':
                                        if not self._dbg_watches:
                                            sys.stderr.write("<no watches>\n")
                                        else:
                                            for i, w in enumerate(self._dbg_watches, 1):
                                                sys.stderr.write(f"  {i}: {w}\n")
                                        continue
                                    if isinstance(cmd_txt, str) and low.startswith('wd '):
                                        idx_s = cmd_txt[3:].strip()
                                        try:
                                            idx = int(idx_s)
                                            if 1 <= idx <= len(self._dbg_watches):
                                                removed = self._dbg_watches.pop(idx - 1)
                                                sys.stderr.write(f"removed watch: {removed}\n")
                                            else:
                                                sys.stderr.write("invalid watch index\n")
                                        except Exception:
                                            sys.stderr.write("usage: wd N\n")
                                        continue
                                    if low == 'wc':
                                        self._dbg_watches.clear()
                                        sys.stderr.write("cleared watches\n")
                                        continue
                                    if isinstance(cmd_txt, str) and low.startswith('b '):
                                        # Add a breakpoint (file:line?COND or :line?COND or bare line)
                                        spec = cmd_txt[2:].strip()
                                        cond_str: str | None = None
                                        try:
                                            if '?' in spec:
                                                spec, cond_str = spec.split('?', 1)
                                                cond_str = cond_str.strip() or None
                                            if ':' in spec:
                                                fpart, ln = spec.rsplit(':', 1)
                                                fpart = fpart.strip()
                                                line_val = int(ln.strip())
                                                if not fpart:
                                                    fpart = str(cur_file or '')
                                            else:
                                                line_val = int(spec.strip())
                                                fpart = str(cur_file or '')
                                            if fpart:
                                                nf = self._dbg_norm_path(fpart)
                                                m = self._dbg_breaks.get(nf)
                                                if m is None:
                                                    m = {}
                                                    self._dbg_breaks[nf] = m
                                                m[line_val] = cond_str
                                                # Ensure single entry in list for numbering
                                                if (nf, line_val, cond_str) not in self._dbg_bp_list:
                                                    replaced = False
                                                    for i, (bf, bln, _c) in enumerate(self._dbg_bp_list):
                                                        if bf == nf and bln == line_val:
                                                            self._dbg_bp_list[i] = (nf, line_val, cond_str)
                                                            replaced = True
                                                            break
                                                    if not replaced:
                                                        self._dbg_bp_list.append((nf, line_val, cond_str))
                                                cond_s = f"?{cond_str}" if cond_str else ""
                                                sys.stderr.write(f"added breakpoint: {Path(nf).name}:{line_val}{cond_s}\n")
                                        except Exception:
                                            sys.stderr.write("invalid breakpoint spec\n")
                                        continue
                                    if low == 'bl':
                                        if not self._dbg_bp_list:
                                            sys.stderr.write("<no breakpoints>\n")
                                        else:
                                            for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                                                cond_s = f"?{bcond}" if bcond else ""
                                                sys.stderr.write(f"  {i}: {Path(bf).name}:{bln}{cond_s}\n")
                                        continue
                                    if isinstance(cmd_txt, str) and low.startswith('bd '):
                                        idx_s = cmd_txt[3:].strip()
                                        try:
                                            idx = int(idx_s)
                                            if 1 <= idx <= len(self._dbg_bp_list):
                                                bf, bln, _ = self._dbg_bp_list.pop(idx - 1)
                                                m = self._dbg_breaks.get(bf)
                                                if m is not None:
                                                    try:
                                                        m.pop(bln, None)
                                                    except Exception:
                                                        pass
                                                    if not m:
                                                        self._dbg_breaks.pop(bf, None)
                                                sys.stderr.write("removed breakpoint\n")
                                            else:
                                                sys.stderr.write("invalid breakpoint index\n")
                                        except Exception:
                                            sys.stderr.write("usage: bd N\n")
                                        continue
                                    if low == 'bc':
                                        self._dbg_bp_list.clear()
                                        self._dbg_breaks.clear()
                                        sys.stderr.write("cleared breakpoints\n")
                                        continue
                                    if low in ('h', 'help', '?'):
                                        sys.stderr.write("commands: c, n, s, bt, l, p <expr>, w <expr>, wl, wd N, wc, b <spec>, bl, bd N, bc\n")
                                        sys.stderr.write("aliases: r = continue\n")
                                        continue
                                    sys.stderr.write("Unknown command. Use c, n, s, bt, l, p <expr>, w <expr>.\n")
                                # end while True
                            except Exception:
                                # If interactive handling fails, fall back to continue
                                self._dbg_mode = None
                                processed_interactive = True
                        # Process a single queued command (non-interactive path); default is continue
                        # In JSON mode, commands are already handled above to keep sequencing deterministic.
                        if not processed_interactive and not self._dbg_json:
                            cmd = None
                            if self._dbg_cmd_queue:
                                cmd = self._dbg_cmd_queue.pop(0)
                            # Normalize lowercase for matching, but retain original for payload parsing after 'b '
                            low_cmd = (cmd.lower() if isinstance(cmd, str) else None)
                            if low_cmd == 's':
                                self._dbg_mode = 'step'
                            elif low_cmd == 'n':
                                self._dbg_mode = 'next'
                                self._dbg_next_depth = len(frames)
                            elif low_cmd in ('c', 'r') or cmd is None:
                                # Continue clears stepping state
                                self._dbg_mode = None
                                # Keep suppression until we move to a different file:line
                            elif low_cmd == 'bl':
                                # Listing already included (JSON) or will be printed in text mode below; no state change
                                pass
                            elif isinstance(cmd, str) and low_cmd.startswith('b '):
                                # Parse and add a new breakpoint: spec can be file:line?COND or :line?COND
                                spec = cmd[2:].strip()
                                cond_str: str | None = None
                                try:
                                    if '?' in spec:
                                        spec, cond_str = spec.split('?', 1)
                                        cond_str = cond_str.strip() or None
                                    if ':' in spec:
                                        fpart, ln = spec.rsplit(':', 1)
                                        fpart = fpart.strip()
                                        line_val = int(ln.strip())
                                        if not fpart:
                                            fpart = str(cur_file or '')
                                    else:
                                        # bare line -> use current file
                                        line_val = int(spec.strip())
                                        fpart = str(cur_file or '')
                                    if fpart:
                                        nf = self._dbg_norm_path(fpart)
                                        # Install in map and list (avoid duplicates)
                                        m = self._dbg_breaks.get(nf)
                                        if m is None:
                                            m = {}
                                            self._dbg_breaks[nf] = m
                                        m[line_val] = cond_str
                                        # Ensure single entry in list for numbering
                                        if (nf, line_val, cond_str) not in self._dbg_bp_list:
                                            # If same file/line existed with a different cond, replace first occurrence
                                            replaced = False
                                            for i, (bf, bln, _c) in enumerate(self._dbg_bp_list):
                                                if bf == nf and bln == line_val:
                                                    self._dbg_bp_list[i] = (nf, line_val, cond_str)
                                                    replaced = True
                                                    break
                                            if not replaced:
                                                self._dbg_bp_list.append((nf, line_val, cond_str))
                                except Exception:
                                    pass
                            # After handling, fall-through to execute instruction
                    elif reason is not None and not self._dbg_json:
                        # Text mode: if next command requests a breakpoint list, print a simple listing to stderr
                        try:
                            next_cmd_txt = None
                            if self._dbg_cmd_queue:
                                next_cmd_txt = str(self._dbg_cmd_queue[0]).strip().lower()
                            if next_cmd_txt == 'bl':
                                try:
                                    sys.stderr.write("Breakpoints:\n")
                                    for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, start=1):
                                        if bcond:
                                            sys.stderr.write(f"  {i}: {bf}:{bln}?{bcond}\n")
                                        else:
                                            sys.stderr.write(f"  {i}: {bf}:{bln}\n")
                                except Exception:
                                    pass
                        except Exception:
                            pass

                # Profile opcode execution
                if self.profile:
                    k = op.name
                    self.profile_counts[k] = self.profile_counts.get(k, 0) + 1

                steps += 1

                # Step-based sampling
                if self._trace_every_ns is not None and self.trace_every is None:
                    # When only time-based sampling is configured, disable step sampling
                    step_ok = False
                else:
                    step_ok = (self.trace_every is None) or (self.trace_every <= 1) or (steps % int(self.trace_every) == 0)
                # Time-based sampling (emit first record unconditionally)
                time_ok = True
                if self._trace_every_ns is not None:
                    now_ns = time.perf_counter_ns()
                    rel_ns = max(0, now_ns - getattr(self, '_trace_start_perf_ns', 0))
                    last = getattr(self, '_trace_last_emit_ns', None)
                    time_ok = (last is None) or (rel_ns - int(last) >= int(self._trace_every_ns))
                do_trace = self.trace and (step_ok or time_ok)
                # Apply trace filter early (before building heavy snapshots)
                if do_trace and (
                    self._tf_ops is not None or self._tf_op_prefixes is not None or
                    self._tf_ops_exclude is not None or self._tf_op_prefixes_exclude is not None or
                    self._tf_ip_min is not None or self._tf_ip_max is not None or
                    self._tf_ip_gt is not None or self._tf_ip_lt is not None or
                    self._tf_fn is not None or self._tf_fn_prefixes is not None or
                    self._tf_fn_exclude is not None or self._tf_fn_prefixes_exclude is not None or
                    self._tf_file is not None or self._tf_file_prefixes is not None or
                    self._tf_file_exclude is not None or self._tf_file_prefixes_exclude is not None or
                    getattr(self, '_tf_label_only', False)
                ):
                    opname = op.name
                    ip_now = fr.ip - 1
                    upper = opname.upper()
                    # Positive allowlist: if specified, must match
                    if self._tf_ops is not None or self._tf_op_prefixes is not None or self._tf_op_regex is not None:
                        ok = False
                        if self._tf_ops is not None and upper in self._tf_ops:
                            ok = True
                        if (not ok) and (self._tf_op_prefixes is not None) and any(upper.startswith(p) for p in self._tf_op_prefixes):
                            ok = True
                        if (not ok) and (self._tf_op_regex is not None) and any(r.search(opname) for r in self._tf_op_regex):
                            ok = True
                        if not ok:
                            do_trace = False
                    # Negative denylist: if specified and matches, exclude
                    if do_trace and (self._tf_ops_exclude is not None or self._tf_op_prefixes_exclude is not None or self._tf_op_regex_exclude is not None):
                        deny = False
                        if self._tf_ops_exclude is not None and upper in self._tf_ops_exclude:
                            deny = True
                        if (not deny) and (self._tf_op_prefixes_exclude is not None) and any(upper.startswith(p) for p in self._tf_op_prefixes_exclude):
                            deny = True
                        if (not deny) and (self._tf_op_regex_exclude is not None) and any(r.search(opname) for r in self._tf_op_regex_exclude):
                            deny = True
                        if deny:
                            do_trace = False
                    # Function name filters
                    if do_trace and (self._tf_fn is not None or self._tf_fn_prefixes is not None or self._tf_fn_exclude is not None or self._tf_fn_prefixes_exclude is not None or self._tf_fn_regex is not None or self._tf_fn_regex_exclude is not None):
                        # Determine current function name (if in a function frame)
                        cur_fn = None
                        try:
                            if fr.fn is not None:
                                nm = getattr(fr.fn, 'name', None)
                                if isinstance(nm, str) and nm:
                                    cur_fn = nm
                        except Exception:
                            cur_fn = None
                        cur_fn_u = cur_fn.upper() if isinstance(cur_fn, str) else None
                        # Allowlist: if present, require a match; None names do not match
                        if self._tf_fn is not None or self._tf_fn_prefixes is not None or self._tf_fn_regex is not None:
                            ok = False
                            if cur_fn_u is not None and self._tf_fn is not None and cur_fn_u in self._tf_fn:
                                ok = True
                            if (not ok) and (cur_fn_u is not None) and (self._tf_fn_prefixes is not None) and any(cur_fn_u.startswith(p) for p in self._tf_fn_prefixes):
                                ok = True
                            if (not ok) and (isinstance(cur_fn, str)) and (self._tf_fn_regex is not None) and any(r.search(cur_fn) for r in self._tf_fn_regex):
                                ok = True
                            if not ok:
                                do_trace = False
                        # Denylist
                        if do_trace and (self._tf_fn_exclude is not None or self._tf_fn_prefixes_exclude is not None or self._tf_fn_regex_exclude is not None) and (cur_fn_u is not None or isinstance(cur_fn, str)):
                            deny = False
                            if self._tf_fn_exclude is not None and cur_fn_u in self._tf_fn_exclude:
                                deny = True
                            if (not deny) and (self._tf_fn_prefixes_exclude is not None) and (cur_fn_u is not None) and any(cur_fn_u.startswith(p) for p in self._tf_fn_prefixes_exclude):
                                deny = True
                            if (not deny) and (isinstance(cur_fn, str)) and (self._tf_fn_regex_exclude is not None) and any(r.search(cur_fn) for r in self._tf_fn_regex_exclude):
                                deny = True
                            if deny:
                                do_trace = False
                    # File name filters
                    if do_trace and (self._tf_file is not None or self._tf_file_prefixes is not None or self._tf_file_exclude is not None or self._tf_file_prefixes_exclude is not None or self._tf_file_regex is not None or self._tf_file_regex_exclude is not None):
                        # Determine current file name from function's chunk or frame's chunk
                        cur_file = None
                        try:
                            if fr.fn is not None:
                                cur_file = getattr(fr.fn.chunk, 'name', None)
                        except Exception:
                            cur_file = None
                        if cur_file is None:
                            try:
                                cur_file = getattr(fr.chunk, 'name', None)
                            except Exception:
                                cur_file = None
                        cur_file_u = cur_file.upper() if isinstance(cur_file, str) else None
                        # Allowlist
                        if self._tf_file is not None or self._tf_file_prefixes is not None or self._tf_file_regex is not None:
                            ok = False
                            if cur_file_u is not None and self._tf_file is not None and cur_file_u in self._tf_file:
                                ok = True
                            if (not ok) and (cur_file_u is not None) and (self._tf_file_prefixes is not None) and any(cur_file_u.startswith(p) for p in self._tf_file_prefixes):
                                ok = True
                            if (not ok) and (isinstance(cur_file, str)) and (self._tf_file_regex is not None) and any(r.search(cur_file) for r in self._tf_file_regex):
                                ok = True
                            if not ok:
                                do_trace = False
                        # Denylist
                        if do_trace and (self._tf_file_exclude is not None or self._tf_file_prefixes_exclude is not None or self._tf_file_regex_exclude is not None) and (cur_file_u is not None or isinstance(cur_file, str)):
                            deny = False
                            if self._tf_file_exclude is not None and cur_file_u in self._tf_file_exclude:
                                deny = True
                            if (not deny) and (self._tf_file_prefixes_exclude is not None) and (cur_file_u is not None) and any(cur_file_u.startswith(p) for p in self._tf_file_prefixes_exclude):
                                deny = True
                            if (not deny) and (isinstance(cur_file, str)) and (self._tf_file_regex_exclude is not None) and any(r.search(cur_file) for r in self._tf_file_regex_exclude):
                                deny = True
                            if deny:
                                do_trace = False
                    if do_trace and self._tf_ip_min is not None and ip_now < int(self._tf_ip_min):
                        do_trace = False
                    if do_trace and self._tf_ip_max is not None and ip_now > int(self._tf_ip_max):
                        do_trace = False
                    if do_trace and self._tf_ip_gt is not None and not (ip_now > int(self._tf_ip_gt)):
                        do_trace = False
                    if do_trace and self._tf_ip_lt is not None and not (ip_now < int(self._tf_ip_lt)):
                        do_trace = False
                    if do_trace and getattr(self, '_tf_label_only', False) and (ip_now not in fr.label_targets):
                        do_trace = False

                if do_trace:
                    # Lightweight trace line: ip/op/arg and current stack size
                    ip_str = f"{fr.ip - 1:04d}"
                    arg_str = (str(int(arg)) if arg is not None else "")
                    # Update last emit timestamp if using time-based sampling
                    if self._trace_every_ns is not None:
                        try:
                            now_ns2 = time.perf_counter_ns()
                            rel_ns2 = max(0, now_ns2 - getattr(self, '_trace_start_perf_ns', 0))
                            self._trace_last_emit_ns = rel_ns2
                        except Exception:
                            # If clock fails, leave last_emit unchanged
                            pass
                    # Helper to write either text or JSON record
                    def _write_trace_line(text: str | None = None, obj: dict | None = None) -> None:
                        fp = self._trace_fp
                        # Helper to possibly rotate the trace file based on max bytes
                        def _maybe_rotate(next_len_bytes: int) -> None:
                            if getattr(self, '_trace_fp', None) is None:
                                return
                            # Triggers: size threshold OR time boundary crossed
                            rotate = False
                            # Size-based
                            try:
                                max_b = getattr(self, '_trace_max_bytes', None)
                                if max_b is not None and max_b > 0:
                                    cur_written = getattr(self, '_trace_written_bytes', 0)
                                    if cur_written + max(0, int(next_len_bytes)) > int(max_b):
                                        rotate = True
                            except Exception:
                                pass
                            # Time-based
                            try:
                                iv = getattr(self, '_trace_rotate_interval_s', None)
                                if iv:
                                    now = getattr(self, '_trace_now', time.time)()
                                    nxt = getattr(self, '_trace_next_rotate_epoch', None)
                                    if nxt is None:
                                        base = int(now // int(iv)) * int(iv)
                                        self._trace_next_rotate_epoch = float(base + int(iv))
                                    elif float(now) >= float(nxt):
                                        rotate = True
                            except Exception:
                                pass
                            if not rotate:
                                return
                            # Perform rotation: shift N-1..1 up, move base -> .1, reopen base fresh
                            try:
                                base = str(self.trace_out)
                                keep = int(getattr(self, '_trace_rotate_keep', 5))
                                # Close current
                                try:
                                    cur_fp = getattr(self, '_trace_fp', None)
                                    if cur_fp is not None:
                                        cur_fp.close()
                                except Exception:
                                    pass
                                # Shift existing rotated files
                                for i in range(keep - 1, 0, -1):
                                    old = f"{base}.{i}"
                                    new = f"{base}.{i+1}"
                                    if os.path.exists(old):
                                        try:
                                            os.replace(old, new)
                                        except Exception:
                                            pass
                                # Move current base to .1 if exists
                                if os.path.exists(base):
                                    try:
                                        os.replace(base, f"{base}.1")
                                    except Exception:
                                        pass
                                # Reopen new base file
                                if getattr(self, 'trace_gzip', False):
                                    self._trace_fp = gzip.open(base, 'wt', encoding='utf-8')  # type: ignore[assignment]
                                else:
                                    self._trace_fp = open(base, 'w', encoding='utf-8')
                                # Reset counter
                                self._trace_written_bytes = 0
                                # Advance next rotation boundary when time-based rotation is enabled
                                try:
                                    iv = getattr(self, '_trace_rotate_interval_s', None)
                                    if iv:
                                        now = getattr(self, '_trace_now', time.time)()
                                        base2 = int(now // int(iv)) * int(iv)
                                        self._trace_next_rotate_epoch = float(base2 + int(iv))
                                except Exception:
                                    self._trace_next_rotate_epoch = None
                            except Exception:
                                # On any error, fallback to stdout mode for subsequent writes
                                self._trace_fp = None
                                fp = None
                                self._trace_written_bytes = 0
                        # Serialize line
                        if self.trace_json and obj is not None:
                            line = json.dumps(obj, ensure_ascii=False) + "\n"
                            if fp:
                                # Rotation check based on encoded byte length
                                try:
                                    b = line.encode('utf-8')
                                except Exception:
                                    b = (line or '').encode('utf-8')
                                _maybe_rotate(len(b))
                                fp = self._trace_fp  # update if rotated
                                if fp:
                                    fp.write(line)
                                    try:
                                        fp.flush()
                                    except Exception:
                                        pass
                                    self._trace_written_bytes += len(b)
                                else:
                                    sys.stdout.write(line)
                            else:
                                sys.stdout.write(line)
                        elif text is not None:
                            line = text + "\n"
                            if fp:
                                try:
                                    b = line.encode('utf-8')
                                except Exception:
                                    b = (line or '').encode('utf-8')
                                _maybe_rotate(len(b))
                                fp = self._trace_fp
                                if fp:
                                    fp.write(line)
                                    try:
                                        fp.flush()
                                    except Exception:
                                        pass
                                    self._trace_written_bytes += len(b)
                                else:
                                    print(text)
                            else:
                                print(text)
                    if self.trace_verbose:
                        def _lim(txt: str) -> str:
                            lim = getattr(self, 'trace_repr_limit', None)
                            if lim is None:
                                return txt
                            try:
                                n = int(lim)
                            except Exception:
                                return txt
                            if n <= 0 or len(txt) <= n:
                                return txt
                            return txt[:n] + "..."
                        # Show a compact snapshot of the stack (repr) and try stack depth
                        snap = _lim(repr(stack))
                        try_depth = len(fr.try_stack)
                        msg = f"TRACE {ip_str}: {op.name} {arg_str} | stack_size={len(stack)} | stack={snap} | try_depth={try_depth}"
                        if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                            msg += f" | label=L{fr.ip - 1}"
                        if self.trace_locals:
                            # Print locals snapshot as well
                            msg += f" | locals={_lim(repr(fr.locals))}"
                        # Optional upvalues snapshot if we have function metadata
                        ups_render: List[str] = []
                        if getattr(self, 'trace_upvalues', False) and fr.fn is not None and fr.fn.upvalue_names:
                            def _uv_base(f: FunctionValue) -> int:
                                uvb = getattr(f, 'upvalue_base', None)
                                if isinstance(uvb, int):
                                    return uvb
                                return f.nparams + (1 if f.vararg else 0) + (1 if f.kwvar else 0)
                            base = _uv_base(fr.fn)
                            nup = len(fr.fn.upvalue_names or [])
                            for i in range(nup):
                                idx = base + i
                                if 0 <= idx < len(fr.locals):
                                    val = fr.locals[idx]
                                    if getattr(self, 'trace_upvalues_names', False):
                                        name = fr.fn.upvalue_names[i]
                                        ups_render.append(f"{name}={repr(val)}")
                                    else:
                                        ups_render.append(repr(val))
                            if getattr(self, 'trace_upvalues_names', False):
                                msg += f" | upvalues={{" + _lim(", ".join(ups_render)) + "}}"
                            else:
                                msg += f" | upvalues=[" + _lim(", ".join(ups_render)) + "]"
                        loc = None
                        if getattr(self, 'trace_src', False):
                            loc = ins.loc if 'ins' in locals() else None
                            if loc is not None:
                                msg += f" | loc=@{loc}"
                        if self.trace_json:
                            rec: dict = {
                                "schema_version": getattr(self, 'trace_schema_version', 1),
                                "run_id": getattr(self, 'trace_run_id', ""),
                                "ts_ns": max(0, time.perf_counter_ns() - getattr(self, '_trace_start_perf_ns', 0)),
                                "ip": fr.ip - 1,
                                "op": op.name,
                                "arg": (int(arg) if arg is not None else None),
                                "stack_size": len(stack),
                                # Heavy fields are gated behind non-lite mode
                                **({} if getattr(self, 'trace_json_lite', False) else {"stack": snap, "try_depth": try_depth}),
                            }
                            if getattr(self, 'trace_tag', None):
                                rec["tag"] = self.trace_tag
                            # Optional metadata: function and file/chunk name
                            if fr.fn is not None:
                                try:
                                    fn_name = getattr(fr.fn, 'name', None)
                                    if fn_name:
                                        rec["fn"] = fn_name
                                except Exception:
                                    pass
                                try:
                                    file_name = getattr(fr.fn.chunk, 'name', None)
                                    if file_name is not None:
                                        rec["file"] = file_name
                                except Exception:
                                    pass
                            else:
                                try:
                                    file_name2 = getattr(fr.chunk, 'name', None)
                                    if file_name2 is not None:
                                        rec["file"] = file_name2
                                except Exception:
                                    pass
                            if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                                rec["label"] = fr.ip - 1
                            if not getattr(self, 'trace_json_lite', False):
                                if self.trace_locals:
                                    rec["locals"] = _lim(repr(fr.locals))
                                if getattr(self, 'trace_upvalues', False) and fr.fn is not None and fr.fn.upvalue_names:
                                    rec["upvalues"] = ups_render
                            if getattr(self, 'trace_src', False):
                                rec["loc"] = list(loc) if loc is not None else None
                            # Apply JSON predicate, if any
                            pred = getattr(self, '_trace_json_filter_pred', None)
                            if (pred is not None) and (not pred(rec)):
                                pass
                            else:
                                _write_trace_line(None, rec)
                        else:
                            _write_trace_line(msg, None)
                    else:
                        base = f"TRACE {ip_str}: {op.name} {arg_str} | stack_size={len(stack)}"
                        if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                            base += f" | label=L{fr.ip - 1}"
                        loc = None
                        if getattr(self, 'trace_src', False):
                            loc = ins.loc if 'ins' in locals() else None
                            if loc is not None:
                                base += f" | loc=@{loc}"
                        if self.trace_json:
                            rec2: dict = {
                                "schema_version": getattr(self, 'trace_schema_version', 1),
                                "run_id": getattr(self, 'trace_run_id', ""),
                                "ts_ns": max(0, time.perf_counter_ns() - getattr(self, '_trace_start_perf_ns', 0)),
                                "ip": fr.ip - 1,
                                "op": op.name,
                                "arg": (int(arg) if arg is not None else None),
                                "stack_size": len(stack),
                            }
                            if getattr(self, 'trace_tag', None):
                                rec2["tag"] = self.trace_tag
                            # Provide light-weight counts when not verbose
                            try:
                                rec2["locals_n"] = len(fr.locals)
                            except Exception:
                                pass
                            try:
                                if fr.fn is not None:
                                    _names = getattr(fr.fn, 'upvalue_names', None)
                                    if isinstance(_names, list):
                                        rec2["upvalues_n"] = len(_names)
                            except Exception:
                                pass
                            # Optional metadata: function and file/chunk name
                            if fr.fn is not None:
                                try:
                                    fn_name = getattr(fr.fn, 'name', None)
                                    if fn_name:
                                        rec2["fn"] = fn_name
                                except Exception:
                                    pass
                                try:
                                    file_name = getattr(fr.fn.chunk, 'name', None)
                                    if file_name is not None:
                                        rec2["file"] = file_name
                                except Exception:
                                    pass
                            else:
                                try:
                                    file_name2 = getattr(fr.chunk, 'name', None)
                                    if file_name2 is not None:
                                        rec2["file"] = file_name2
                                except Exception:
                                    pass
                            if getattr(self, 'trace_labels', False) and (fr.ip - 1) in fr.label_targets:
                                rec2["label"] = fr.ip - 1
                            if getattr(self, 'trace_src', False):
                                rec2["loc"] = list(loc) if loc is not None else None
                            pred = getattr(self, '_trace_json_filter_pred', None)
                            if (pred is not None) and (not pred(rec2)):
                                pass
                            else:
                                _write_trace_line(None, rec2)
                        else:
                            _write_trace_line(base, None)

                if op is Op.CONST:
                    stack.append(fr.chunk.constants[int(arg)])  # type: ignore[arg-type]
                elif op is Op.LOAD_GLOBAL:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    if not isinstance(name, str):
                        raise VMError("LOAD_GLOBAL expects a string constant index")
                    if name in self.globals:
                        stack.append(self.globals[name])
                    elif name in self.builtins:
                        stack.append(self.builtins[name])
                    else:
                        raise VMError(f"Unknown global '{name}'")
                elif op is Op.STORE_GLOBAL:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    if not isinstance(name, str):
                        raise VMError("STORE_GLOBAL expects a string constant index")
                    val = pop()
                    self.globals[name] = val
                elif op is Op.LOAD:
                    slot = fr.locals[int(arg)]  # type: ignore[arg-type]
                    # Transparent cell unboxing for locals
                    if isinstance(slot, Cell):
                        stack.append(slot.value)
                    else:
                        stack.append(slot)
                elif op is Op.STORE:
                    val = pop()
                    idx = int(arg)  # type: ignore[arg-type]
                    cur = fr.locals[idx]
                    if isinstance(cur, Cell):
                        cur.value = val
                    else:
                        fr.locals[idx] = val
                elif op is Op.ADD:
                    b = pop(); a = pop()
                    stack.append(a + b)
                elif op is Op.SUB:
                    b = pop(); a = pop()
                    stack.append(a - b)
                elif op is Op.MUL:
                    b = pop(); a = pop()
                    stack.append(a * b)
                elif op is Op.DIV:
                    b = pop(); a = pop()
                    stack.append(a / b)
                elif op is Op.MOD:
                    b = pop(); a = pop()
                    stack.append(a % b)
                elif op is Op.FLOORDIV:
                    b = pop(); a = pop()
                    stack.append(a // b)
                elif op is Op.POW:
                    b = pop(); a = pop()
                    stack.append(a ** b)
                elif op is Op.DUP:
                    a = pop(); stack.append(a); stack.append(a)
                elif op is Op.NEG:
                    a = pop(); stack.append(-a)
                elif op is Op.NOT:
                    a = pop(); stack.append(not a)
                elif op is Op.AND:
                    b = pop(); a = pop(); stack.append(a & b)
                elif op is Op.OR:
                    b = pop(); a = pop()
                    if isinstance(a, dict) and isinstance(b, dict):
                        r = a.copy(); r.update(b); stack.append(r)
                    else:
                        stack.append(a | b)
                elif op is Op.XOR:
                    b = pop(); a = pop(); stack.append(a ^ b)
                elif op is Op.NOT_BITWISE:
                    a = pop(); stack.append(~a)
                elif op is Op.SHL:
                    b = pop(); a = pop(); stack.append(a << b)
                elif op is Op.SHR:
                    b = pop(); a = pop(); stack.append(a >> b)
                elif op is Op.MAKE_LIST:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(list(vals))
                elif op is Op.MAKE_TUPLE:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(tuple(vals))
                elif op is Op.MAKE_DICT:
                    n = int(arg or 0)
                    # Expect 2*n items on stack: ... key value ... in evaluation order
                    items = [pop() for _ in range(2*n)][::-1]
                    d: dict[Any, Any] = {}
                    for i in range(0, len(items), 2):
                        k = items[i]; v = items[i+1]
                        d[k] = v
                    stack.append(d)
                elif op is Op.MAKE_SET:
                    n = int(arg or 0)
                    vals = [pop() for _ in range(n)][::-1]
                    stack.append(set(vals))
                elif op is Op.INDEX:
                    idx = pop(); seq = pop(); stack.append(seq[idx])
                elif op is Op.SLICE:
                    mask = int(arg or 0)
                    step = end = start = None
                    if mask & 4:
                        step = pop()
                    if mask & 2:
                        end = pop()
                    if mask & 1:
                        start = pop()
                    seq = pop()
                    stack.append(seq[slice(start, end, step)])
                elif op is Op.LIST_APPEND:
                    val = pop(); lst = pop(); lst.append(val); stack.append(lst)
                elif op is Op.LIST_EXTEND:
                    it = pop(); lst = pop(); lst.extend(it); stack.append(lst)
                elif op is Op.SET_ADD:
                    val = pop(); st = pop(); st.add(val); stack.append(st)
                elif op is Op.DICT_SET:
                    val = pop(); key = pop(); d = pop(); d[key] = val; stack.append(d)
                elif op is Op.DICT_UPDATE:
                    mapping = pop(); d = pop(); d.update(mapping); stack.append(d)
                elif op is Op.IN:
                    container = pop(); item = pop(); stack.append(item in container)
                elif op is Op.LEN:
                    a = pop(); stack.append(len(a))
                elif op is Op.GET_ITER:
                    it = iter(pop())
                    stack.append(it)
                elif op is Op.FOR_ITER:
                    it = stack[-1]
                    try:
                        nxt = next(it)
                        stack.append(nxt)
                    except StopIteration:
                        pop()  # remove iterator
                        fr.ip = int(arg)  # type: ignore[arg-type]  # jump out
                elif op is Op.POP:
                    pop()
                elif op is Op.SWAP:
                    a = pop(); b = pop(); stack.append(a); stack.append(b)
                elif op is Op.ROT3:
                    a = pop(); b = pop(); ctop = pop(); stack.append(b); stack.append(a); stack.append(ctop)
                elif op is Op.JUMP:
                    fr.ip = int(arg)  # type: ignore[arg-type]
                elif op is Op.JUMP_IF_FALSE:
                    cond = pop()
                    if not cond:
                        fr.ip = int(arg)  # type: ignore[arg-type]
                elif op is Op.CMP:
                    # arg codes: 0:'<', 1:'<=', 2:'>', 3:'>=', 4:'==', 5:'!='
                    b = pop(); a = pop()
                    if arg == 0:
                        stack.append(a < b)
                    elif arg == 1:
                        stack.append(a <= b)
                    elif arg == 2:
                        stack.append(a > b)
                    elif arg == 3:
                        stack.append(a >= b)
                    elif arg == 4:
                        stack.append(a == b)
                    elif arg == 5:
                        stack.append(a != b)
                    else:  # pragma: no cover
                        raise VMError(f"Invalid CMP arg: {arg}")
                elif op is Op.ISINSTANCE:
                    typ = pop(); obj = pop();
                    try:
                        stack.append(isinstance(obj, typ))
                    except Exception as e:
                        raise VMError(f"Invalid isinstance check: {e}") from e
                elif op is Op.LOAD_CURRENT_EXC:
                    # Push the current exception object for this frame
                    stack.append(fr.current_exc)
                elif op is Op.CALL:
                    argc = int(arg or 0)
                    args = [pop() for _ in range(argc)][::-1]
                    callee = pop()
                    if isinstance(callee, FunctionValue):
                        # Create new frame
                        new_fr = Frame(callee.chunk)
                        # Mark the function metadata for tracing (no behavioral impact)
                        new_fr.fn = callee
                        # Bind positional params
                        for i in range(min(callee.nparams, len(args))):
                            new_fr.locals[i] = args[i]
                        # Seed defaults sentinel if needed
                        if getattr(callee, 'default_sentinel', None) is not None:
                            for i in range(len(args), callee.nparams):
                                new_fr.locals[i] = callee.default_sentinel  # type: ignore[attr-defined]
                        frames.append(new_fr)
                    elif isinstance(callee, Closure):
                        fn = callee.fn
                        new_fr = Frame(fn.chunk)
                        new_fr.fn = fn
                        # Make a mapping of upvalue names -> indices
                        if fn.upvalue_names:
                            # Extend locals to accommodate any upvalue slots at the end
                            # We'll append captured values after parameter locals
                            base = _upvalue_base(fn)
                            need = base + len(fn.upvalue_names)
                            if len(new_fr.locals) < need:
                                new_fr.locals.extend([None] * (need - len(new_fr.locals)))
                            for i, name in enumerate(fn.upvalue_names):
                                # Store captured value in extended locals area
                                new_fr.locals[base + i] = callee.upvalues[i]
                        # Bind args
                        for i in range(min(fn.nparams, len(args))):
                            new_fr.locals[i] = args[i]
                        if getattr(fn, 'default_sentinel', None) is not None:
                            for i in range(len(args), fn.nparams):
                                new_fr.locals[i] = fn.default_sentinel  # type: ignore[attr-defined]
                        frames.append(new_fr)
                    elif callable(callee):
                        try:
                            res = callee(*args)
                        except Exception as e:
                            raise VMError(f"Callable raised: {e}") from e
                        stack.append(res)
                    else:
                        raise VMError("Attempted to call a non-function value")
                elif op is Op.PUSH_TRY:
                    # arg is jump target for handler
                    fr.try_stack.append(int(arg or 0))
                elif op is Op.POP_TRY:
                    if fr.try_stack:
                        fr.try_stack.pop()
                elif op is Op.RAISE:
                    exc = pop() if stack else None
                    fr.current_exc = exc
                    # Unwind to nearest handler in this frame
                    while True:
                        if fr.try_stack:
                            handler_ip = fr.try_stack.pop()
                            fr.ip = handler_ip
                            break
                        # No handler in this frame; unwind stack/frame
                        frames.pop()
                        if not frames:
                            # Uncaught; raise VMError
                            raise VMError(f"Uncaught exception: {exc}")
                        fr = frames[-1]
                    # handler will read fr.current_exc as needed
                elif op is Op.RERAISE:
                    exc = fr.current_exc
                    # Clear current frame marker and cascade like RAISE
                    while True:
                        if fr.try_stack:
                            handler_ip = fr.try_stack.pop()
                            fr.ip = handler_ip
                            break
                        frames.pop()
                        if not frames:
                            raise VMError(f"Uncaught exception: {exc}")
                        fr = frames[-1]
                elif op is Op.LOAD_ATTR:
                    # arg is index of attribute name constant
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    obj = pop()
                    # First, support Python objects directly
                    try:
                        val = getattr(obj, name)
                    except Exception:
                        # Fallback to mapping style
                        try:
                            val = obj[name]
                        except Exception as e:  # pragma: no cover
                            raise VMError(f"Attribute '{name}' not found") from e
                    stack.append(val)
                elif op is Op.STORE_ATTR:
                    name = fr.chunk.constants[int(arg)]  # type: ignore[arg-type]
                    val = pop(); obj = pop()
                    try:
                        setattr(obj, name, val)
                    except Exception:
                        try:
                            obj[name] = val
                        except Exception as e:  # pragma: no cover
                            raise VMError(f"Cannot set attribute '{name}'") from e
                elif op is Op.CALL_EX:
                    # Stack: ..., callee, pos_list, kw_dict
                    kw = pop(); pos = pop(); callee = pop()
                    if not isinstance(pos, list) or not isinstance(kw, dict):
                        raise VMError("CALL_EX expects (pos_list, kw_dict)")
                    if isinstance(callee, FunctionValue):
                        # Create frame
                        new_fr = Frame(callee.chunk)
                        new_fr.fn = callee
                        # Basic positional binding to defined params; extra go to vararg if present
                        params = callee.params or [f"p{i}" for i in range(callee.nparams)]
                        vararg_name = callee.vararg
                        kwvar_name = callee.kwvar
                        # Bind positional up to nparams
                        nbind = min(len(params), len(pos))
                        for i in range(nbind):
                            new_fr.locals[i] = pos[i]
                        # Seed remaining param locals with a sentinel when defaults exist
                        if getattr(callee, 'default_sentinel', None) is not None:
                            for i in range(nbind, len(params)):
                                new_fr.locals[i] = callee.default_sentinel  # type: ignore[attr-defined]
                        # Remaining positional -> vararg tuple if available
                        if len(pos) > nbind:
                            if vararg_name is not None:
                                vararg_index = len(params)
                                if vararg_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (vararg_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[vararg_index] = tuple(pos[nbind:])
                        # Keyword binding by name
                        if kw:
                            for i, pname in enumerate(params):
                                cur = new_fr.locals[i]
                                sentinel = getattr(callee, 'default_sentinel', None)
                                if sentinel is not None:
                                    is_missing = (cur is sentinel)  # type: ignore[comparison-overlap]
                                else:
                                    is_missing = (cur is None)
                                if is_missing and pname in kw:
                                    new_fr.locals[i] = kw.pop(pname)
                            if kw and kwvar_name is not None:
                                kw_index = len(params) + (1 if vararg_name is not None else 0)
                                if kw_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (kw_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[kw_index] = dict(kw)
                        frames.append(new_fr)
                    elif isinstance(callee, Closure):
                        fn = callee.fn
                        new_fr = Frame(fn.chunk)
                        new_fr.fn = fn
                        params = fn.params or [f"p{i}" for i in range(fn.nparams)]
                        vararg_name = fn.vararg
                        kwvar_name = fn.kwvar
                        # Bind positional up to nparams
                        nbind = min(len(params), len(pos))
                        for i in range(nbind):
                            new_fr.locals[i] = pos[i]
                        # Seed remaining param locals with a sentinel when defaults exist
                        if getattr(fn, 'default_sentinel', None) is not None:
                            for i in range(nbind, len(params)):
                                new_fr.locals[i] = fn.default_sentinel  # type: ignore[attr-defined]
                        # Remaining positional -> vararg tuple if available
                        if len(pos) > nbind:
                            if vararg_name is not None:
                                vararg_index = len(params)
                                if vararg_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (vararg_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[vararg_index] = tuple(pos[nbind:])
                        # Keyword binding by name
                        if kw:
                            for i, pname in enumerate(params):
                                cur = new_fr.locals[i]
                                sentinel = getattr(fn, 'default_sentinel', None)
                                if sentinel is not None:
                                    is_missing = (cur is sentinel)  # type: ignore[comparison-overlap]
                                else:
                                    is_missing = (cur is None)
                                if is_missing and pname in kw:
                                    new_fr.locals[i] = kw.pop(pname)
                            if kw and kwvar_name is not None:
                                kw_index = len(params) + (1 if vararg_name is not None else 0)
                                if kw_index >= len(new_fr.locals):
                                    new_fr.locals.extend([None] * (kw_index - len(new_fr.locals) + 1))  # type: ignore[list-item]
                                new_fr.locals[kw_index] = dict(kw)
                        # Attach upvalues after parameter locals
                        if fn.upvalue_names:
                            base = _upvalue_base(fn)
                            need = base + len(fn.upvalue_names)
                            if len(new_fr.locals) < need:
                                new_fr.locals.extend([None] * (need - len(new_fr.locals)))
                            for i, _ in enumerate(fn.upvalue_names):
                                new_fr.locals[base + i] = callee.upvalues[i]
                        frames.append(new_fr)
                    elif callable(callee):
                        try:
                            res = callee(*pos, **kw)
                        except Exception as e:
                            raise VMError(f"Callable raised: {e}") from e
                        stack.append(res)
                    else:
                        raise VMError("Attempted to call a non-function value")
                elif op is Op.CLOSURE:
                    nup = int(arg or 0)
                    # Pop upvalues in reverse eval order, then the function
                    ups = [pop() for _ in range(nup)][::-1]
                    fn = pop()
                    if not isinstance(fn, FunctionValue):
                        raise VMError("CLOSURE expects a FunctionValue on stack")
                    stack.append(Closure(fn, ups))
                elif op is Op.LOAD_UPVALUE:
                    # Compiler provides effective local slot index where upvalue lives
                    idx = int(arg or 0)
                    slot = fr.locals[idx]
                    if isinstance(slot, Cell):
                        stack.append(slot.value)
                    else:
                        stack.append(slot)
                elif op is Op.STORE_UPVALUE:
                    # Store into an upvalue slot (effective local index)
                    val = pop()
                    idx = int(arg or 0)
                    slot = fr.locals[idx]
                    if isinstance(slot, Cell):
                        slot.value = val
                    else:
                        # If not a cell, upgrade the slot to a cell to allow sharing
                        fr.locals[idx] = Cell(val)
                elif op is Op.CAPTURE_UPVALUE:
                    # Ensure the given local slot is a Cell; push the Cell reference
                    idx = int(arg or 0)
                    cur = fr.locals[idx]
                    if isinstance(cur, Cell):
                        cell = cur
                    else:
                        cell = Cell(cur)
                        fr.locals[idx] = cell
                    stack.append(cell)
                elif op is Op.RETURN:
                    ret = pop() if stack else None
                    frames.pop()
                    if not frames:
                        return ret
                    stack.append(ret)
                else:  # pragma: no cover - defensive
                    raise VMError(f"Unknown opcode: {op}")
        finally:
            # Close trace output if opened
            if self._trace_fp is not None:
                try:
                    self._trace_fp.close()
                except Exception:
                    pass
            if self.profile and self.profile_counts:
                total = sum(self.profile_counts.values())
                # Sorting
                sort_by = (self.profile_sort or 'count')
                order = (self.profile_order or ('asc' if sort_by == 'name' else 'desc'))
                if sort_by == 'name':
                    # Simple lexicographic sort by opcode name
                    reverse = (order == 'desc')
                    sorted_items = sorted(self.profile_counts.items(), key=lambda x: x[0], reverse=reverse)
                else:
                    # Sort by count, tie-break by name (stable). Implement explicit ascending/descending.
                    if order == 'asc':
                        sorted_items = sorted(self.profile_counts.items(), key=lambda x: (x[1], x[0]))
                    else:
                        sorted_items = sorted(self.profile_counts.items(), key=lambda x: (-x[1], x[0]))
                if isinstance(self.profile_topn, int) and self.profile_topn > 0:
                    sorted_items = sorted_items[: self.profile_topn]
                # Apply thresholds (min percentage and/or min count)
                if sorted_items:
                    total = sum(self.profile_counts.values())
                    if self.profile_min_pct is not None:
                        try:
                            thr = float(self.profile_min_pct)
                            sorted_items = [it for it in sorted_items if (100.0 * it[1] / total) >= thr]
                        except Exception:
                            pass
                    if self.profile_min_count is not None:
                        try:
                            thr_c = int(self.profile_min_count)
                            sorted_items = [it for it in sorted_items if it[1] >= thr_c]
                        except Exception:
                            pass
                # Build outputs
                # Optionally compute category groupings
                cat_data = None
                if getattr(self, 'profile_categories', False):
                    def _cat(opname: str) -> str:
                        # grouping by common semantics
                        arith = {"ADD","SUB","MUL","DIV","MOD","FLOORDIV","POW","NEG","NOT","CMP","IN","LEN","ISINSTANCE"}
                        control = {"JUMP","JUMP_IF_FALSE","RETURN","PUSH_TRY","POP_TRY","RAISE","RERAISE"}
                        calls = {"CALL","CALL_EX","CLOSURE"}
                        stackops = {"POP","DUP","SWAP","ROT3"}
                        collections = {"MAKE_LIST","MAKE_TUPLE","MAKE_DICT","MAKE_SET","LIST_APPEND","LIST_EXTEND","SET_ADD","DICT_SET","DICT_UPDATE","INDEX","SLICE","GET_ITER","FOR_ITER"}
                        data = {"CONST","LOAD","STORE","LOAD_GLOBAL","STORE_GLOBAL","LOAD_ATTR","STORE_ATTR","LOAD_UPVALUE","STORE_UPVALUE","CAPTURE_UPVALUE","LOAD_CURRENT_EXC"}
                        if opname in arith:
                            return "arith/logic"
                        if opname in control:
                            return "control"
                        if opname in calls:
                            return "call"
                        if opname in stackops:
                            return "stack"
                        if opname in collections:
                            return "collections"
                        if opname in data:
                            return "data"
                        return "other"
                    cats: dict[str, int] = {}
                    for name, cnt in self.profile_counts.items():
                        c = _cat(name)
                        cats[c] = cats.get(c, 0) + cnt
                    cat_data = sorted(cats.items(), key=lambda x: (-x[1], x[0]))

                if getattr(self, 'profile_json', False):
                    items = [
                        {
                            "op": name,
                            "count": cnt,
                            "pct": (100.0 * cnt / total) if total else 0.0,
                        }
                        for name, cnt in sorted_items
                    ]
                    payload = {"total": total, "ops": items}
                    if cat_data is not None:
                        payload["categories"] = [
                            {"category": k, "count": v, "pct": (100.0 * v / total) if total else 0.0}
                            for k, v in cat_data
                        ]
                    out_text = json.dumps(payload, ensure_ascii=False)
                else:
                    # Text summary
                    lines = [f"; VM profile: instruction counts (total={total})"]
                    for name, cnt in sorted_items:
                        pct = (100.0 * cnt / total) if total else 0.0
                        lines.append(f";  {name:12s} {cnt:8d}  {pct:5.1f}%")
                    if cat_data is not None:
                        lines.append("; by category:")
                        for k, v in cat_data:
                            pct = (100.0 * v / total) if total else 0.0
                            lines.append(f";  {k:12s} {v:8d}  {pct:5.1f}%")
                    out_text = "\n".join(lines)
                # Emit to stdout or file
                if self.profile_out and self.profile_out != '-':
                    try:
                        with open(self.profile_out, 'w', encoding='utf-8') as f:
                            f.write(out_text)
                            if not out_text.endswith("\n"):
                                f.write("\n")
                    except Exception:
                        # Fallback to stdout on any file I/O error
                        print(out_text)
                else:
                    # Only print the human-readable summary if not exporting with quiet flag
                    if not (self.profile_export and self.profile_quiet_summary):
                        print(out_text)

                # Optional export to external formats (e.g., speedscope, chrome trace)
                try:
                    exp = (self.profile_export or '').lower() if isinstance(self.profile_export, str) else ''
                    if exp == 'speedscope':
                        ss_frames = [{"name": name} for name, _ in sorted_items]
                        # One sample per opcode frame; weights reflect counts
                        ss_samples = [[i] for i in range(len(ss_frames))]
                        ss_weights = [cnt for _, cnt in sorted_items]
                        speedscope_payload = {
                            "$schema": "https://www.speedscope.app/file-format-schema.json",
                            "shared": {"frames": ss_frames},
                            "profiles": [
                                {
                                    "type": "sampled",
                                    "name": "EL VM opcodes",
                                    "unit": "samples",
                                    "startValue": 0,
                                    "endValue": int(total),
                                    "samples": ss_samples,
                                    "weights": ss_weights,
                                }
                            ],
                        }
                        export_text = json.dumps(speedscope_payload, ensure_ascii=False)
                        target = self.profile_export_out
                        if target and target != '-':
                            try:
                                with open(target, 'w', encoding='utf-8') as f:
                                    f.write(export_text)
                            except Exception:
                                # Fallback to stdout on any file I/O error
                                print(export_text)
                        else:
                            print(export_text)
                    elif exp == 'chrome':
                        # Produce a minimal Chrome Trace Events JSON. We serialize each opcode as
                        # a complete event (ph='X') laid out back-to-back on a fake timeline where
                        # duration equals the opcode count. Units are microseconds for compatibility.
                        # This is not a time profile but allows visual inspection of op distribution.
                        events = []
                        ts_us = 0
                        for name, cnt in sorted_items:
                            dur = int(cnt)
                            events.append({
                                "name": name,
                                "ph": "X",
                                "ts": ts_us,
                                "dur": dur,
                                "pid": 1,
                                "tid": 1,
                                "args": {"count": cnt},
                            })
                            ts_us += dur
                        chrome_payload = {"traceEvents": events}
                        export_text = json.dumps(chrome_payload, ensure_ascii=False)
                        target = self.profile_export_out
                        if target and target != '-':
                            try:
                                with open(target, 'w', encoding='utf-8') as f:
                                    f.write(export_text)
                            except Exception:
                                print(export_text)
                        else:
                            print(export_text)
                    elif exp == 'collapsed':
                        # Emit 'collapsed stacks' format: each line is a semicolon-separated stack
                        # followed by a space and a count. We don't have call stacks here, so we
                        # model each opcode as a single-frame stack: "OPCODE count".
                        # This can be consumed by flamegraph tools to visualize distribution.
                        lines = [f"{name} {cnt}" for name, cnt in sorted_items]
                        export_text = "\n".join(lines) + ("\n" if lines else "")
                        target = self.profile_export_out
                        if target and target != '-':
                            try:
                                with open(target, 'w', encoding='utf-8') as f:
                                    f.write(export_text)
                            except Exception:
                                print(export_text)
                        else:
                            print(export_text)
                    elif exp == 'csv':
                        # Simple CSV with headers: op,count,pct
                        rows = ["op,count,pct"]
                        for name, cnt in sorted_items:
                            pct = (100.0 * cnt / total) if total else 0.0
                            rows.append(f"{name},{cnt},{pct:.4f}")
                        export_text = "\n".join(rows) + "\n"
                        target = self.profile_export_out
                        if target and target != '-':
                            try:
                                with open(target, 'w', encoding='utf-8') as f:
                                    f.write(export_text)
                            except Exception:
                                print(export_text)
                        else:
                            print(export_text)
                except Exception:
                    pass

        return None
