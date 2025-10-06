from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, cast, Callable

from .ast_nodes import (
    Assign,
    DestructureAssign,
    DestructureAssignNested,
    Binary,
    Block,
    Call,
    Expr,
    ExprStmt,
    ClassDef,
    For,
    FuncDef,
    If,
    Index,
    SliceExpr,
    ListLiteral,
    DictLiteral,
    SetLiteral,
    TupleLiteral,
    ListComprehension,
    DictComprehension,
    SetComprehension,
    StarPattern,
    InterpString,
    Literal,
    Return,
    Break,
    Continue,
    PassStmt,
    AssertStmt,
    RaiseStmt,
    TryExcept,
    ImportStmt,
    FromImportStmt,
    With,
    Match,
    Case as CaseNode,
    Pattern as PatternNode,
    WildcardPattern,
    LiteralPattern,
    VarPattern,
    TuplePattern,
    DictPattern,
    OrPattern,
    StarRestPattern,
    Stmt,
    Unary,
    Var,
    While,
)


class RuntimeErrorEL(Exception):
    pass

class UserExceptionEL(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__(repr(value))


@dataclass
class ExceptionClass:
    name: str
    base: 'ExceptionClass | None' = None

    def __call__(self, value=None):
        return {'__type__': self, 'value': value}

    def is_instance(self, obj):
        if isinstance(obj, dict) and '__type__' in obj:
            cur = obj['__type__']
            while cur is not None:
                if cur is self:
                    return True
                cur = cur.base
        return False


@dataclass
class Function:
    name: str
    params: List[str]
    body: Block
    closure: "Env"

    def __call__(self, interp: "Interpreter", args: List[Any]):
        # If this is a bound method, we'll inject 'self' into the local env,
        # not into the positional arguments. Methods in EL don't declare 'self'.
        # Retrieve default expression ASTs stored on the underlying FuncDef instance (monkey-patched in parser)
        # We attach them onto the Function wrapper likewise when function object is created.
        defaults = getattr(self, "_default_exprs", {})  # param -> Expr AST
        # Evaluate defaults at call time in closure environment
        total_params = len(self.params)
        provided = len(args)
        vararg_name = getattr(self, 'vararg', None)
        kwvar_name = getattr(self, 'kwvar', None)
        if vararg_name is None and provided > total_params:
            raise RuntimeErrorEL(f"{self.name} expects at most {total_params} args, got {provided}")
        filled: Dict[str, Any] = {}
        for i, name in enumerate(self.params):
            if i < provided:
                filled[name] = args[i]
            else:
                if name in defaults:
                    filled[name] = interp.eval_expr(defaults[name])
                else:
                    raise RuntimeErrorEL(f"Missing required argument '{name}' for {self.name}")
        if vararg_name:
            if provided > total_params:
                filled[vararg_name] = args[total_params:]
            else:
                filled[vararg_name] = []
        if kwvar_name:
            # kwvar filled later in call site after keyword resolution
            filled[kwvar_name] = getattr(self, '_pending_kw_capture', {})
            if hasattr(self, '_pending_kw_capture'):
                delattr(self, '_pending_kw_capture')
        local = Env(parent=self.closure)
        # Inject implicit 'self' for bound methods
        if hasattr(self, '_bound_self'):
            bound_self_obj = getattr(self, '_bound_self')
            local.define('self', bound_self_obj)
            # Provide the owning class for this method binding to support super()
            if hasattr(self, '_bound_class'):
                local.define('__bound_class__', getattr(self, '_bound_class'))
            # Preserve any outer 'self' (e.g., tests may stash values there) under a hidden name
            # Search up the closure chain for an existing 'self' binding
            env_cursor = self.closure
            while env_cursor is not None:
                if 'self' in env_cursor.values:
                    outer_self_val = env_cursor.values['self']
                    local.define('__outer_self__', outer_self_val)
                    break
                env_cursor = env_cursor.parent
        for k, v in filled.items():
            local.define(k, v)
        try:
            interp.exec_block(self.body, local)
        except ReturnSignal as r:
            return r.value
        return None


@dataclass
class ELClass:
    name: str
    base: 'ELClass | None'
    attrs: Dict[str, Any]

    def __call__(self, interp: "Interpreter", args: List[Any]):
        # Constructor protocol: if __init__ exists, call it with (self, *args)
        instance = ELInstance(self)
        try:
            init = self.get_attr('__init__')
        except RuntimeErrorEL:
            init = None
        if isinstance(init, Function):
            # Bind 'self' and call
            bound = bind_function(init, instance)
            bound_name = init.name or '__init__'
            call_line = 0
            interp.call_stack.append((bound_name, call_line, interp.current_file_name))
            try:
                bound(interp, args)
            except ReturnSignal:
                # ignore return value from __init__
                pass
            finally:
                interp.call_stack.pop()
        return instance

    def get_attr(self, name: str):
        if name in self.attrs:
            return self.attrs[name]
        if self.base is not None:
            return self.base.get_attr(name)
        raise RuntimeErrorEL(f"Attribute '{name}' not found on class '{self.name}'")

    def set_attr(self, name: str, value: Any):
        self.attrs[name] = value


@dataclass
class ELInstance:
    cls: ELClass
    fields: Dict[str, Any] | None = None

    def __post_init__(self):
        if self.fields is None:
            self.fields = {}

    def get_attr(self, name: str):
        if self.fields and name in self.fields:
            return self.fields[name]
        # Manual resolution over MRO to retain origin class for super()
        cur: Optional[ELClass] = self.cls
        origin: Optional[ELClass] = None
        val: Any = None
        while cur is not None:
            if name in cur.attrs:
                val = cur.attrs[name]
                origin = cur
                break
            cur = cur.base
        if origin is None:
            raise RuntimeErrorEL(f"Attribute '{name}' not found on instance of '{self.cls.name}'")
        if isinstance(val, Function):
            return bind_function(val, self, origin)
        return val

    def set_attr(self, name: str, value: Any):
        if self.fields is None:
            self.fields = {}
        self.fields[name] = value


def bind_function(fn: Function, self_obj: ELInstance, owner_class: Optional["ELClass"] = None) -> Function:
    # Create a bound copy of Function that injects 'self' when called
    bound = Function(fn.name, fn.params, fn.body, fn.closure)
    if hasattr(fn, "_default_exprs"):
        setattr(bound, "_default_exprs", getattr(fn, "_default_exprs"))
    if hasattr(fn, 'vararg'):
        setattr(bound, 'vararg', getattr(fn, 'vararg'))
    if hasattr(fn, 'kwvar'):
        setattr(bound, 'kwvar', getattr(fn, 'kwvar'))
    setattr(bound, '_bound_self', self_obj)
    if owner_class is not None:
        setattr(bound, '_bound_class', owner_class)
    return bound


@dataclass
class ELSuper:
    current_class: "ELClass"
    instance: ELInstance

    def get_attr(self, name: str):
        # Lookup starts from base of current_class
        base = self.current_class.base
        while base is not None:
            if name in base.attrs:
                val = base.attrs[name]
                if isinstance(val, Function):
                    return bind_function(val, self.instance, base)
                return val
            base = base.base
        raise RuntimeErrorEL(f"Attribute '{name}' not found in super of '{self.current_class.name}'")


@dataclass
class BuiltinFunction:
    name: str
    impl: Callable[["Interpreter", List[Any], Dict[str, Any]], Any]

    def __call__(self, interp: "Interpreter", args: List[Any]):
        # Keyword args are captured on the callee similarly to Function
        kw = getattr(self, '_pending_kw_capture', {}) if hasattr(self, '_pending_kw_capture') else {}
        if hasattr(self, '_pending_kw_capture'):
            delattr(self, '_pending_kw_capture')
        return self.impl(interp, args, kw)


class ReturnSignal(Exception):
    def __init__(self, value: Any):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass


class Env:
    def __init__(self, parent: Optional["Env"] = None):
        self.parent = parent
        self.values: Dict[str, Any] = {}

    def define(self, name: str, value: Any):
        self.values[name] = value

    def assign(self, name: str, value: Any):
        if name in self.values:
            self.values[name] = value
            return
        if self.parent:
            self.parent.assign(name, value)
            return
        self.values[name] = value  # define if not exists

    def get(self, name: str) -> Any:
        if name in self.values:
            return self.values[name]
        if self.parent:
            return self.parent.get(name)
        raise RuntimeErrorEL(f"Undefined variable '{name}'")


class Interpreter:
    def __init__(self):
        self.globals = Env()
        self.env = self.globals
        self.install_builtins()
        self.call_stack: list[tuple[str, int, str]] = []  # (function name, line, file)
        self.module_cache: dict[str, dict] = {}
        self.module_search_path: list[str] = ['.']
        self.current_exception = None
        self._install_exception_classes()
        self.current_file_name: str = "<script>"
        self.last_stmt_line: int = 0
        self._source_line_cache: dict[str, list[str]] = {}
        # Controls whether the on-disk AST cache is used for imports. Defaults to True.
        # Can be overridden by environment variable EL_DISABLE_AST_CACHE (truthy -> disable).
        self.enable_ast_cache: bool = True
        # Debugger state (opt-in)
        self._dbg_enabled: bool = False
        self._dbg_mode: str = 'cont'   # 'cont' | 'step' | 'next'
        self._dbg_next_depth: int | None = None
        # Breakpoints: (file, line) -> optional condition string
        self._dbg_breaks: dict[tuple[str, int], Optional[str]] = {}
        # Keep an ordered list for user-visible indices
        self._dbg_bp_list: list[tuple[str, int, Optional[str]]] = []
        self._dbg_cmd_queue: list[str] = []
        self._dbg_paused_once: bool = False
        # Watches: list of expressions evaluated on each pause
        self._dbg_watches: list[str] = []

    def _install_exception_classes(self):
        base = ExceptionClass('BaseException')
        value_err = ExceptionClass('ValueError', base)
        runtime_err = ExceptionClass('RuntimeError', base)
        self.globals.define('BaseException', base)
        self.globals.define('ValueError', value_err)
        self.globals.define('RuntimeError', runtime_err)

    def install_builtins(self):
        from .builtins import install_builtins as _install
        _install(self.globals)
        # Add language-aware builtins implemented here to avoid import cycles
        def _super_impl(interp: "Interpreter", args: List[Any], kwargs: Dict[str, Any]):
            if args or kwargs:
                raise RuntimeErrorEL("super() takes no arguments in EL")
            # Expect to be called within a method: env should contain 'self' and '__bound_class__'
            try:
                inst = interp.env.get('self')
            except RuntimeErrorEL:
                raise RuntimeErrorEL("super() called outside of a method")
            if not isinstance(inst, ELInstance):
                raise RuntimeErrorEL("super() requires 'self' to be an instance")
            try:
                owner_cls = interp.env.get('__bound_class__')
            except RuntimeErrorEL:
                raise RuntimeErrorEL("super() cannot determine the current class")
            if not isinstance(owner_cls, ELClass):
                raise RuntimeErrorEL("super() internal error: invalid class context")
            return ELSuper(owner_cls, inst)
        self.globals.define('super', BuiltinFunction('super', _super_impl))

    # --- Debugger internals ---
    def debug_enable(self, pause_at_start: bool = True):
        self._dbg_enabled = True
        # By default, break at first statement when debugger is enabled.
        # Callers may disable this to rely solely on explicit breakpoints.
        self._dbg_mode = 'step' if pause_at_start else 'cont'
        self._dbg_paused_once = False
        if not hasattr(self, '_dbg_json'):
            self._dbg_json = False  # when True, emit JSON pause events to stderr
        if not hasattr(self, '_dbg_event_seq'):
            self._dbg_event_seq = 0

    def debug_set_breakpoints(self, bps: list[tuple[str, int, Optional[str]]]):
        # Accept triplets (file, line, cond) or degrade cond=None if missing
        self._dbg_breaks = {}
        self._dbg_bp_list = []
        seen: set[tuple[str, int]] = set()
        for bp in bps:
            try:
                f, ln, cond = bp  # type: ignore[misc]
            except Exception:
                f, ln = bp[0], bp[1]  # type: ignore[index]
                cond = None
            key = (f, ln)
            if key in seen:
                continue
            seen.add(key)
            self._dbg_breaks[key] = cond
            self._dbg_bp_list.append((f, ln, cond))

    def debug_feed_commands(self, commands: str):
        import re as _re
        # Split on ; or , only to preserve spaces inside expressions for p/watch commands
        parts = [x.strip() for x in _re.split(r'[;,]+', commands) if x and x.strip()]
        self._dbg_cmd_queue.extend(parts)

    def debug_add_watch(self, expr: str):
        if isinstance(expr, str) and expr.strip():
            self._dbg_watches.append(expr.strip())

    def _maybe_debug_pause(self):
        if not getattr(self, '_dbg_enabled', False):
            return
        file = str(Path(self.current_file_name).resolve()) if isinstance(self.current_file_name, str) and self.current_file_name else '<script>'
        line = int(self.last_stmt_line or 0)
        # Decide if we should pause
        should_break = False
        depth = len(self.call_stack)
        br_cond = None
        # Capture start site markers for step/next semantics
        start_file = getattr(self, '_dbg_start_file', None)
        start_line = getattr(self, '_dbg_start_line', None)
        if isinstance(getattr(self, '_dbg_breaks', None), dict) and (file, line) in self._dbg_breaks:
            br_cond = self._dbg_breaks.get((file, line))
            should_break = True
        elif getattr(self, '_dbg_mode', 'cont') == 'step':
            # For single-step, pause only after we move beyond the starting site
            if not (start_file == file and isinstance(start_line, int) and start_line == line):
                should_break = True
        elif getattr(self, '_dbg_mode', 'cont') == 'next' and getattr(self, '_dbg_next_depth', None) is not None:
            nd = getattr(self, '_dbg_next_depth')
            # Do not pause while deeper than the starting depth (inside a callee)
            if depth < nd:
                should_break = True
            elif depth == nd:
                # At same depth: wait until we move off the starting site
                if not (start_file == file and isinstance(start_line, int) and start_line == line):
                    should_break = True
        if not should_break:
            return
        # Evaluate conditional breakpoint if present; if falsey, skip pause
        if br_cond is not None and isinstance(br_cond, str) and br_cond.strip():
            try:
                if not self.truthy(self._eval_in_env(br_cond, self.env)):
                    return
            except Exception:
                # If condition fails to eval, ignore condition and pause
                pass
        self._debug_loop(file, line)

    def _debug_loop(self, file: str, line: int):
        import sys as _sys
        import os as _os
        # Determine function name and condition/reason
        fn_name = self.call_stack[-1][0] if self.call_stack else '<module>'
        has_bp = isinstance(getattr(self, '_dbg_breaks', None), dict) and ((file, line) in self._dbg_breaks)
        br_cond = self._dbg_breaks.get((file, line)) if has_bp else None
        reason = 'breakpoint' if has_bp else ('step' if self._dbg_mode == 'step' else ('next' if self._dbg_mode == 'next' else 'pause'))
        if getattr(self, '_dbg_json', False):
            # Optional path normalization for JSON consumers
            try:
                _paths_mode = getattr(self, '_dbg_json_paths', None)
            except Exception:
                _paths_mode = None
            def _norm_path(p: str) -> str:
                try:
                    pn = str(_os.path.abspath(p))
                except Exception:
                    pn = str(p)
                if _paths_mode == 'posix':
                    try:
                        return pn.replace('\\', '/')
                    except Exception:
                        return pn
                return pn
            # Build watches snapshot
            watches_list: list[dict[str, Any]] = []
            # Ensure values are JSON-serializable; fallback to repr for complex objects
            def _json_safe(v: Any) -> Any:
                try:
                    if v is None or isinstance(v, (bool, int, float, str)):
                        return v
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
            for w in getattr(self, '_dbg_watches', []) or []:
                entry: dict[str, Any] = {'expr': w}
                try:
                    val = self._eval_in_env(w, self.env)
                    entry['value'] = _json_safe(val)
                except Exception as _e:
                    entry['error'] = str(_e)
                watches_list.append(entry)
            evt: dict[str, Any] = {
                'event': 'pause',
                'seq': int(getattr(self, '_dbg_event_seq', 0)),
                'file': _norm_path(file),
                'line': int(line),
                'function': fn_name,
                'reason': reason,
                'engine': 'interp',
                'schema_version': 1,
                'condition': br_cond,
                'watches': watches_list,
            }
            # Verbose mode: include frames and locals
            if getattr(self, '_dbg_json_verbose', False):
                try:
                    frames: list[dict[str, Any]] = []
                    for name, ln, f in self.call_stack:
                        frames.append({'function': name, 'line': int(ln), 'file': _norm_path(f)})
                    evt['frames'] = frames
                except Exception:
                    pass
                try:
                    # Snapshot locals in current scope (shallow copy, non-serializable values will be best-effort JSON encoded by Python)
                    if hasattr(self, 'env') and hasattr(self.env, 'values'):
                        # Sanitize locals for JSON consumers
                        evt['locals'] = { str(k): _json_safe(v) for k, v in dict(self.env.values).items() }
                except Exception:
                    pass
            # Optionally include a breakpoint listing when 'bl' is the next queued command
            try:
                next_cmd = None
                if self._dbg_cmd_queue:
                    try:
                        next_cmd = str(self._dbg_cmd_queue[0]).strip().lower()
                    except Exception:
                        next_cmd = None
                if next_cmd == 'bl':
                    try:
                        bp_json: list[dict[str, Any]] = []
                        for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, start=1):
                            bp_json.append({
                                'index': i,
                                'file': _norm_path(bf),
                                'line': bln,
                                'condition': bcond,
                            })
                        evt['breakpoints'] = bp_json
                    except Exception:
                        pass
            except Exception:
                pass
            try:
                import json as _json
                _line = _json.dumps(evt, ensure_ascii=False)
                print(_line, file=_sys.stderr)
                # Optional tee to a file if configured by CLI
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
            except Exception:
                # Fallback to a compact text when JSON fails
                print(f"[DBG/JSONFAIL] {Path(file).name}:{line} in {fn_name}", file=_sys.stderr)
            # bump seq
            try:
                self._dbg_event_seq = int(getattr(self, '_dbg_event_seq', 0)) + 1
            except Exception:
                self._dbg_event_seq = 0
        else:
            # Print location and a short excerpt in human mode
            src_line = self._get_source_line(file, line)
            prompt = f"[DBG] {Path(file).name}:{line} in {fn_name}\n> {src_line}"
            print(prompt, file=_sys.stderr)
            # Optional inline 'bl' listing if requested as the next queued command
            try:
                next_cmd_txt = None
                if self._dbg_cmd_queue:
                    next_cmd_txt = str(self._dbg_cmd_queue[0]).strip().lower()
                if next_cmd_txt == 'bl':
                    if not self._dbg_bp_list:
                        print("<no breakpoints>", file=_sys.stderr)
                    else:
                        for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                            cond_s = f"?{bcond}" if bcond else ""
                            print(f"  {i}: {Path(bf).name}:{bln}{cond_s}", file=_sys.stderr)
            except Exception:
                pass
        # Show watches
        if getattr(self, '_dbg_watches', None):
            for w in self._dbg_watches:
                try:
                    val = self._eval_in_env(w, self.env)
                    print(f"  watch {w} => {val}", file=_sys.stderr)
                except Exception as _e:
                    print(f"  watch {w} => <error: {_e}>", file=_sys.stderr)
        # Consume commands from queue or stdin
        while True:
            cmd = None
            if self._dbg_cmd_queue:
                cmd = self._dbg_cmd_queue.pop(0)
            else:
                try:
                    if getattr(self, '_dbg_json', False):
                        # In JSON mode, do not prompt on stdin; auto-continue when no scripted commands
                        cmd = 'c'
                    else:
                        print("(c=cont, n=next, s=step, bt=stack, l=list, p expr, w expr, b spec, bl, bd N, bc, wl, wd N, wc, help)", file=_sys.stderr)
                        cmd = input("dbg> ").strip()
                except Exception:
                    cmd = 'c'
            if isinstance(cmd, str) and cmd:
                # Normalize: retain original for payload after first token
                low = cmd.lower()
            else:
                low = 'c'
            if low in ('c', 'r', 'cont', 'continue'):
                self._dbg_mode = 'cont'
                self._dbg_next_depth = None
                # Clear start markers
                try:
                    self._dbg_start_file = None
                    self._dbg_start_line = None
                except Exception:
                    pass
                return
            if low in ('n', 'next'):
                self._dbg_mode = 'next'
                self._dbg_next_depth = len(self.call_stack)
                # Record starting site (file/line) to avoid immediate re-pause
                try:
                    self._dbg_start_file = file
                    self._dbg_start_line = int(line)
                except Exception:
                    pass
                return
            if low in ('s', 'step'):
                self._dbg_mode = 'step'
                # Record starting site (file/line) to avoid immediate re-pause
                try:
                    self._dbg_start_file = file
                    self._dbg_start_line = int(line)
                except Exception:
                    pass
                return
            if low in ('bt', 'where', 'stack'):
                self._print_stack(_sys)
                continue
            if low in ('l', 'list'):
                self._print_context(file, line, _sys)
                continue
            # Print current expression value
            if low.startswith('p '):
                expr = cmd[2:].strip()
                if expr:
                    try:
                        val = self._eval_in_env(expr, self.env)
                        print(val, file=_sys.stderr)
                    except Exception as _e:
                        print(f"<error: {_e}>", file=_sys.stderr)
                continue
            # Add a watch expression (persist across pauses)
            if low.startswith('w '):
                expr = cmd[2:].strip()
                if expr:
                    self.debug_add_watch(expr)
                    print(f"added watch: {expr}", file=_sys.stderr)
                continue
            # List watches
            if low == 'wl':
                if not self._dbg_watches:
                    print("<no watches>", file=_sys.stderr)
                else:
                    for i, w in enumerate(self._dbg_watches, 1):
                        print(f"  {i}: {w}", file=_sys.stderr)
                continue
            # Delete a watch by index
            if low.startswith('wd '):
                arg = cmd[3:].strip()
                try:
                    idx = int(arg)
                    if 1 <= idx <= len(self._dbg_watches):
                        removed = self._dbg_watches.pop(idx - 1)
                        print(f"removed watch: {removed}", file=_sys.stderr)
                    else:
                        print("invalid watch index", file=_sys.stderr)
                except Exception:
                    print("usage: wd N", file=_sys.stderr)
                continue
            # Clear all watches
            if low == 'wc':
                self._dbg_watches.clear()
                print("cleared watches", file=_sys.stderr)
                continue
            # Breakpoint commands: add/list/delete/clear
            if low.startswith('b '):
                spec = cmd[2:].strip()
                if spec:
                    bp = self._parse_break_spec(spec, file)
                    if bp is None:
                        print("invalid breakpoint spec", file=_sys.stderr)
                    else:
                        f, ln, cond = bp
                        key = (f, ln)
                        if key not in self._dbg_breaks:
                            self._dbg_breaks[key] = cond
                            self._dbg_bp_list.append(bp)
                        else:
                            self._dbg_breaks[key] = cond
                        cond_s = f"?{cond}" if cond else ""
                        print(f"added breakpoint: {Path(f).name}:{ln}{cond_s}", file=_sys.stderr)
                continue
            if low == 'bl':
                if not self._dbg_bp_list:
                    print("<no breakpoints>", file=_sys.stderr)
                else:
                    for i, (bf, bln, bcond) in enumerate(self._dbg_bp_list, 1):
                        cond_s = f"?{bcond}" if bcond else ""
                        print(f"  {i}: {Path(bf).name}:{bln}{cond_s}", file=_sys.stderr)
                continue
            if low.startswith('bd '):
                arg = cmd[3:].strip()
                try:
                    idx = int(arg)
                    if 1 <= idx <= len(self._dbg_bp_list):
                        bf, bln, _ = self._dbg_bp_list.pop(idx - 1)
                        self._dbg_breaks.pop((bf, bln), None)
                        print("removed breakpoint", file=_sys.stderr)
                    else:
                        print("invalid breakpoint index", file=_sys.stderr)
                except Exception:
                    print("usage: bd N", file=_sys.stderr)
                continue
            if low == 'bc':
                self._dbg_bp_list.clear()
                self._dbg_breaks.clear()
                print("cleared breakpoints", file=_sys.stderr)
                continue
            if low in ('h', 'help', '?'):
                # Keep the canonical help line stable for tests
                print("commands: c, n, s, bt, l, p <expr>, w <expr>, wl, wd N, wc, b <spec>, bl, bd N, bc", file=_sys.stderr)
                print("aliases: r = continue", file=_sys.stderr)
                continue
            # Unknown -> help then continue loop
            print("Unknown command. Use c, n, s, bt, l, p <expr>, w <expr>.", file=_sys.stderr)

    def _print_stack(self, _sys):
        if not self.call_stack:
            print("<no stack>", file=_sys.stderr)
            return
        for name, ln, f in reversed(self.call_stack):
            print(f"  at {Path(f).name}:{ln} in {name}", file=_sys.stderr)

    def _print_context(self, file: str, line: int, _sys):
        lines = self._get_source_lines(file)
        if not lines:
            return
        start = max(1, line - 2)
        end = min(len(lines), line + 2)
        for i in range(start, end + 1):
            prefix = '->' if i == line else '  '
            print(f"{prefix} {i:4d} | {lines[i-1].rstrip()}", file=_sys.stderr)

    def _get_source_lines(self, file: str) -> list[str]:
        key = str(Path(file).resolve())
        if key in self._source_line_cache:
            return self._source_line_cache[key]
        try:
            txt = Path(file).read_text(encoding='utf-8')
            lines = txt.splitlines()
            self._source_line_cache[key] = lines
            return lines
        except Exception:
            return []

    def _get_source_line(self, file: str, line: int) -> str:
        lines = self._get_source_lines(file)
        if 1 <= line <= len(lines):
            return lines[line - 1].rstrip()
        return ''

    def _eval_in_env(self, expr_src: str, env: Env) -> Any:
        # Very small expression evaluator: reuse parser/lexer on the fly for a single expression
        try:
            from .lexer import Lexer as _Lexer
            from .parser import Parser as _Parser
            from .ast_nodes import ExprStmt as _ExprStmt, Block as _Block
            toks = _Lexer(expr_src).lex()
            ast = _Parser(toks).parse()
            # Expect a single expression statement; if multiple, evaluate last expression value
            last_val = None
            prev = self.env
            try:
                self.env = env
                if isinstance(ast, _Block):
                    for st in ast.statements:
                        if isinstance(st, _ExprStmt):
                            last_val = self.eval_expr(st.expr)
                return last_val
            finally:
                self.env = prev
        except Exception as e:
            raise e

    def _parse_break_spec(self, spec: str, default_file: str) -> Optional[tuple[str, int, Optional[str]]]:
        s = spec.strip()
        if not s:
            return None
        cond = None
        if '?' in s:
            s, cond = s.split('?', 1)
            cond = cond.strip() or None
        if ':' in s:
            f, ln = s.rsplit(':', 1)
            f = f.strip()
            try:
                line = int(ln.strip())
            except Exception:
                return None
            if not f:
                f = default_file
            return (str(Path(f).resolve()), line, cond)
        # Only line
        try:
            line = int(s)
        except Exception:
            return None
        return (str(Path(default_file).resolve()), line, cond)

    # Execution
    def exec(self, block: Block):
        try:
            self.exec_block(block, self.env)
        except RuntimeErrorEL as e:
            raise self._augment_error(e)

    def exec_block(self, block: Block, env: Env):
        prev = self.env
        try:
            self.env = env
            for stmt in block.statements:
                self.last_stmt_line = getattr(stmt, 'line', 0)
                self.exec_stmt(stmt)
        finally:
            self.env = prev

    def exec_stmt(self, stmt: Stmt):
        # Debugger: pause before executing each statement when enabled
        try:
            self._maybe_debug_pause()
        except AttributeError:
            # Older objects without debugger helpers
            pass
        if isinstance(stmt, ExprStmt):
            self.eval_expr(stmt.expr)
            return
        if isinstance(stmt, ClassDef):
            # Create class environment for methods/attrs
            base_cls = None
            if stmt.base is not None:
                base_val = self.env.get(stmt.base.name)
                if not isinstance(base_val, ELClass):
                    raise RuntimeErrorEL("Base class must be a class")
                base_cls = base_val
            # Temporary env to collect methods as Functions and attributes
            class_env = Env(self.env)
            prev_env = self.env
            try:
                self.env = class_env
                self.exec_block(stmt.body, class_env)
            finally:
                self.env = prev_env
            # Collect attributes (functions and literals) from class_env
            attrs: Dict[str, Any] = {}
            for k, v in class_env.values.items():
                attrs[k] = v
            elcls = ELClass(stmt.name, base_cls, attrs)
            self.env.assign(stmt.name, elcls)
            return
        if isinstance(stmt, Assign):
            # Support simple variable assignment and attribute assignment via name like 'obj.attr' packed into Assign when parser emits Assign only for Var; to enable attribute set, detect name with dot and resolve
            if '.' in stmt.name:
                # Split 'a.b' path
                parts = stmt.name.split('.')
                target = self.env.get(parts[0])
                for p in parts[1:-1]:
                    if isinstance(target, dict):
                        target = target[p]
                    elif isinstance(target, ELInstance):
                        target = target.get_attr(p)
                    elif isinstance(target, ELClass):
                        target = target.get_attr(p)
                    else:
                        raise RuntimeErrorEL("Cannot assign attribute on non-object")
                final_attr = parts[-1]
                value = self.eval_expr(stmt.value)
                if isinstance(target, dict):
                    target[final_attr] = value
                elif isinstance(target, ELInstance):
                    target.set_attr(final_attr, value)
                elif isinstance(target, ELClass):
                    target.set_attr(final_attr, value)
                else:
                    raise RuntimeErrorEL("Cannot assign attribute on non-object")
            else:
                val = self.eval_expr(stmt.value)
                self.env.assign(stmt.name, val)
            return
        if isinstance(stmt, DestructureAssign):
            val = self.eval_expr(stmt.value)
            if not isinstance(val, (list, tuple)):
                raise RuntimeErrorEL("Right side of destructuring must be list or tuple")
            if len(val) != len(stmt.names):
                raise RuntimeErrorEL("Destructuring arity mismatch")
            for name, item in zip(stmt.names, val):
                self.env.assign(name, item)
            return
        if isinstance(stmt, DestructureAssignNested):
            val = self.eval_expr(stmt.value)
            if not isinstance(val, (list, tuple)):
                raise RuntimeErrorEL("Right side of destructuring must be list or tuple")
            self._bind_pattern(stmt.pattern, val)
            return
        from .ast_nodes import AttrAssign as _AttrAssign
        if isinstance(stmt, _AttrAssign):
            target = self.eval_expr(stmt.obj)
            value = self.eval_expr(stmt.value)
            if isinstance(target, ELInstance):
                target.set_attr(stmt.attr, value)
                return
            if isinstance(target, ELClass):
                target.set_attr(stmt.attr, value)
                return
            if isinstance(target, dict):
                target[stmt.attr] = value
                return
            raise RuntimeErrorEL("Cannot set attribute on non-object")
        if isinstance(stmt, If):
            if self.truthy(self.eval_expr(stmt.cond)):
                self.exec_block(stmt.then_branch, Env(self.env))
            else:
                executed = False
                for cond, block in stmt.elifs:
                    if self.truthy(self.eval_expr(cond)):
                        self.exec_block(block, Env(self.env))
                        executed = True
                        break
                if not executed and stmt.else_branch:
                    self.exec_block(stmt.else_branch, Env(self.env))
            return
        if isinstance(stmt, While):
            while self.truthy(self.eval_expr(stmt.cond)):
                try:
                    self.exec_block(stmt.body, Env(self.env))
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return
        if isinstance(stmt, For):
            it = self.eval_expr(stmt.iterable)
            if it is None or not hasattr(it, "__iter__"):
                raise RuntimeErrorEL("Object is not iterable in for-loop", getattr(stmt, 'line', None))
            iterable = cast(Iterable[Any], it)
            for val in iterable:
                loop_env = Env(self.env)
                loop_env.define(stmt.var, val)
                try:
                    self.exec_block(stmt.body, loop_env)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return
        if isinstance(stmt, FuncDef):
            fn = Function(stmt.name, stmt.params, stmt.body, self.env)
            default_exprs = getattr(stmt, "_default_exprs", None)
            if default_exprs:
                setattr(fn, "_default_exprs", default_exprs)
            if getattr(stmt, 'vararg', None):
                setattr(fn, 'vararg', stmt.vararg)
            if getattr(stmt, 'kwvar', None):
                setattr(fn, 'kwvar', stmt.kwvar)
            self.env.define(stmt.name, fn)
            return
        if isinstance(stmt, Return):
            value = self.eval_expr(stmt.value) if stmt.value is not None else None
            raise ReturnSignal(value)
        if isinstance(stmt, Break):
            raise BreakSignal()
        if isinstance(stmt, Continue):
            raise ContinueSignal()
        if isinstance(stmt, PassStmt):
            return
        if isinstance(stmt, AssertStmt):
            cond = self.eval_expr(stmt.expr)
            if not self.truthy(cond):
                msg = self.eval_expr(stmt.message) if stmt.message is not None else "Assertion failed"
                raise RuntimeErrorEL(str(msg), getattr(stmt, 'line', None))
            return
        if isinstance(stmt, RaiseStmt):
            if stmt.expr is None:
                if self.current_exception is None:
                    raise UserExceptionEL(None)
                # re-raise currently stored one
                raise UserExceptionEL(self.current_exception)
            value = self.eval_expr(stmt.expr)
            # Normalize: if already exception instance dict keep; if ExceptionClass produce instance
            if isinstance(value, ExceptionClass):
                value = value()
            elif not (isinstance(value, dict) and '__type__' in value):
                # wrap generic value
                base = self.globals.get('BaseException')
                value = base(value)
            raise UserExceptionEL(value)
        if isinstance(stmt, TryExcept):
            try:
                self.exec_block(stmt.try_block, Env(self.env))
            except UserExceptionEL as ue:
                handled = False
                exc_obj = ue.value
                self.current_exception = exc_obj
                for type_name, var_name, block in stmt.handlers:
                    match = False
                    if type_name is None:
                        match = True
                    else:
                        try:
                            cls = self.env.get(type_name)
                            if isinstance(cls, ExceptionClass):
                                if cls.is_instance(exc_obj):
                                    match = True
                            else:
                                # treat it as variable name (legacy syntax 'except e:')
                                if var_name is None:
                                    var_name = type_name
                                match = True
                                type_name = None
                        except RuntimeErrorEL:
                            # name not found -> treat as variable binding catch-all
                            if var_name is None:
                                var_name = type_name
                            match = True
                            type_name = None
                    if match:
                        handler_env = Env(self.env)
                        if var_name:
                            handler_env.define(var_name, exc_obj.get('value'))
                        self.exec_block(block, handler_env)
                        handled = True
                        break
                if not handled:
                    # rethrow
                    raise
            else:
                if stmt.else_block:
                    self.exec_block(stmt.else_block, Env(self.env))
            finally:
                if stmt.finally_block:
                    self.exec_block(stmt.finally_block, Env(self.env))
                self.current_exception = None
            return
        if isinstance(stmt, ImportStmt):
            full_name = stmt.name
            module_obj = self.load_module(full_name)
            alias = getattr(stmt, 'alias', None)
            if alias:
                # Alias binds to the requested (possibly dotted) module object
                self.env.assign(alias, module_obj)
            else:
                # Without alias, bind the top-level package name for dotted imports
                top = full_name.split('.')[0]
                # Ensure top-level is loaded (load_module on full_name already ensures parents)
                self.env.assign(top, self.module_cache[top])
            return
        if isinstance(stmt, FromImportStmt):
            import os
            import difflib as _difflib
            # Resolve relative imports if present
            target_module = stmt.module
            rel = getattr(stmt, 'relative_level', 0)
            if rel:
                # Determine current module's package context
                cur_name = None
                # Find a module dict whose __file__ matches current_file_name
                for name, mod in self.module_cache.items():
                    if isinstance(mod, dict) and mod.get('__file__') == self.current_file_name:
                        cur_name = name
                        break
                if cur_name is None:
                    # If executing top-level (no module), relative import is invalid
                    raise RuntimeErrorEL("Relative import outside of module (no current module). Add an __init__.el and run inside a package module.")
                parts = cur_name.split('.')
                if len(parts) < rel:
                    raise RuntimeErrorEL(f"Relative import goes beyond top-level package (module '{cur_name}', level={rel})")
                base = parts[:len(parts) - rel]
                if target_module:
                    target_module = '.'.join(base + target_module.split('.'))
                else:
                    target_module = '.'.join(base)
            module_name_resolved = target_module
            module_obj = self.load_module(module_name_resolved)
            # star import
            if len(stmt.names) == 1 and stmt.names[0][0] == '*':
                for k, v in module_obj.items():
                    if not k.startswith('_') and k != '__name__':
                        self.env.assign(k, v)
                # If star-import from a package, also bring immediate submodules
                pkg_dir = module_obj.get('__path__') if isinstance(module_obj, dict) else None
                if isinstance(pkg_dir, str):
                    try:
                        for entry in os.listdir(pkg_dir):
                            if entry.startswith('_'):
                                continue
                            full = os.path.join(pkg_dir, entry)
                            name = None
                            if os.path.isfile(full) and entry.endswith('.el'):
                                name = entry[:-3]
                            elif os.path.isdir(full) and os.path.isfile(os.path.join(full, '__init__.el')):
                                name = entry
                            if name:
                                sub = self.load_module(f"{stmt.module}.{name}")
                                self.env.assign(name, sub)
                    except Exception:
                        pass
                return
            for orig, alias in stmt.names:
                if orig in module_obj:
                    self.env.assign(alias, module_obj[orig])
                    continue
                # If not present as attribute, try importing as submodule: from pkg import mod
                sub_name = f"{module_name_resolved}.{orig}"
                try:
                    sub_mod = self.load_module(sub_name)
                    self.env.assign(alias, sub_mod)
                except RuntimeErrorEL:
                    # Suggest close matches from module exports and immediate submodules
                    keys = [k for k in module_obj.keys() if not k.startswith('_')]
                    pkg_dir = module_obj.get('__path__') if isinstance(module_obj, dict) else None
                    if isinstance(pkg_dir, str):
                        try:
                            for entry in os.listdir(pkg_dir):
                                if entry.startswith('_'):
                                    continue
                                full = os.path.join(pkg_dir, entry)
                                name = None
                                if os.path.isfile(full) and entry.endswith('.el'):
                                    name = entry[:-3]
                                elif os.path.isdir(full) and os.path.isfile(os.path.join(full, '__init__.el')):
                                    name = entry
                                if name and name not in keys:
                                    keys.append(name)
                        except Exception:
                            pass
                    hint = ""
                    if keys:
                        m = _difflib.get_close_matches(orig, keys, n=1, cutoff=0.78)
                        if m:
                            hint = f" (did you mean '{m[0]}'?)"
                    raise RuntimeErrorEL(f"Symbol '{orig}' not found in module '{module_name_resolved}'{hint}")
            return
        if isinstance(stmt, With):
            mgr = self.eval_expr(stmt.expr)
            # Resolve __enter__ and __exit__ from the manager
            def _get_attr(obj, name: str):
                if isinstance(obj, ELInstance):
                    return obj.get_attr(name)
                if isinstance(obj, ELClass):
                    return obj.get_attr(name)
                if isinstance(obj, dict):
                    if name in obj:
                        return obj[name]
                raise RuntimeErrorEL("Object used in 'with' must define __enter__ and __exit__")
            try:
                enter_fn = _get_attr(mgr, '__enter__')
                exit_fn = _get_attr(mgr, '__exit__')
            except RuntimeErrorEL:
                raise
            # Call __enter__
            if isinstance(enter_fn, Function):
                enter_val = enter_fn(self, [])
            elif isinstance(enter_fn, BuiltinFunction):
                enter_val = enter_fn(self, [])
            else:
                raise RuntimeErrorEL("__enter__ is not callable")
            # Prepare environment for the with-body
            ctx_env = Env(self.env)
            if stmt.var is not None:
                ctx_env.define(stmt.var, enter_val)
            try:
                self.exec_block(stmt.body, ctx_env)
            except UserExceptionEL as ue:
                # On EL exception, pass the exception value to __exit__ and possibly suppress
                if isinstance(exit_fn, Function):
                    res = exit_fn(self, [ue.value])
                elif isinstance(exit_fn, BuiltinFunction):
                    res = exit_fn(self, [ue.value])
                else:
                    raise RuntimeErrorEL("__exit__ is not callable")
                if self.truthy(res):
                    return
                raise
            except ReturnSignal:
                # Ensure __exit__(None) is called on returns from within the block
                if isinstance(exit_fn, Function):
                    exit_fn(self, [None])
                elif isinstance(exit_fn, BuiltinFunction):
                    exit_fn(self, [None])
                else:
                    raise RuntimeErrorEL("__exit__ is not callable")
                # Re-raise to unwind
                raise
            except BreakSignal:
                if isinstance(exit_fn, Function):
                    exit_fn(self, [None])
                elif isinstance(exit_fn, BuiltinFunction):
                    exit_fn(self, [None])
                else:
                    raise RuntimeErrorEL("__exit__ is not callable")
                raise
            except ContinueSignal:
                if isinstance(exit_fn, Function):
                    exit_fn(self, [None])
                elif isinstance(exit_fn, BuiltinFunction):
                    exit_fn(self, [None])
                else:
                    raise RuntimeErrorEL("__exit__ is not callable")
                raise
            else:
                # Normal path
                if isinstance(exit_fn, Function):
                    exit_fn(self, [None])
                elif isinstance(exit_fn, BuiltinFunction):
                    exit_fn(self, [None])
                else:
                    raise RuntimeErrorEL("__exit__ is not callable")
            return
        if isinstance(stmt, Match):
            value = self.eval_expr(stmt.expr)
            # Try each case
            for case in stmt.cases:
                env_with_bindings = Env(self.env)
                if self._match_pattern(case.pattern, value, env_with_bindings):
                    if case.guard is not None:
                        prev = self.env
                        try:
                            self.env = env_with_bindings
                            if not self.truthy(self.eval_expr(case.guard)):
                                continue
                        finally:
                            self.env = prev
                    # Execute body with bindings
                    self.exec_block(case.body, env_with_bindings)
                    break
            return
        raise RuntimeErrorEL(f"Unknown statement {stmt}")

    def eval_expr(self, expr: Expr):
        if isinstance(expr, Literal):
            return expr.value
        if isinstance(expr, Var):
            return self.env.get(expr.name)
        if isinstance(expr, Unary):
            r = self.eval_expr(expr.right)
            if expr.op == "-":
                if r is None:
                    raise RuntimeErrorEL("Cannot negate null")
                return -r
            if expr.op == "not":
                return not self.truthy(r)
            raise RuntimeErrorEL(f"Unknown unary operator {expr.op}")
        if isinstance(expr, Binary):
            # Special-case attr to avoid evaluating right as normal expression beyond literal extraction
            if expr.op == 'attr':
                left_val = self.eval_expr(expr.left)
                if not isinstance(expr.right, Literal):
                    raise RuntimeErrorEL("Internal error: attribute name not literal")
                attr_name = expr.right.value
                # Attribute access on module dicts
                if isinstance(left_val, dict):
                    if attr_name not in left_val:
                        # Attempt lazy submodule import if left is a package
                        parent_name = left_val.get('__name__') if isinstance(left_val, dict) else None
                        if isinstance(parent_name, str) and isinstance(attr_name, str):
                            try:
                                sub_mod = self.load_module(parent_name + '.' + attr_name)
                                # Link into parent for future accesses
                                left_val[attr_name] = sub_mod
                            except RuntimeErrorEL:
                                raise RuntimeErrorEL(f"Attribute '{attr_name}' not found")
                        else:
                            raise RuntimeErrorEL(f"Attribute '{attr_name}' not found")
                    return left_val[attr_name]
                # Attribute access on instances
                if isinstance(left_val, ELInstance):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    try:
                        return left_val.get_attr(attr_name)
                    except RuntimeErrorEL:
                        # Fallback: if a special __outer_self__ dict was injected (to emulate super), use it.
                        cur_env = self.env
                        while cur_env is not None:
                            if '__outer_self__' in cur_env.values:
                                outer = cur_env.values['__outer_self__']
                                if isinstance(outer, dict) and attr_name in outer:
                                    return outer[attr_name]
                                break
                            cur_env = cur_env.parent
                        raise
                # Attribute access on classes (class attributes / methods)
                if isinstance(left_val, ELClass):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    try:
                        return left_val.get_attr(attr_name)
                    except RuntimeErrorEL as e:
                        raise e
                # Attribute access on super proxy
                if isinstance(left_val, ELSuper):
                    if not isinstance(attr_name, str):
                        raise RuntimeErrorEL("Invalid attribute name")
                    return left_val.get_attr(attr_name)
                raise RuntimeErrorEL("Left side of '.' must be a module, class, or instance")
            l = self.eval_expr(expr.left)
            r = self.eval_expr(expr.right)
            op = expr.op
            if op == "+":
                return l + r
            if op == "-":
                return l - r
            if op == "*":
                return l * r
            if op == "/":
                return l / r
            if op == "//":
                return l // r
            if op == "%":
                return l % r
            if op == "**":
                return l ** r
            if op == "==":
                return l == r
            if op == "!=":
                return l != r
            if op == "<":
                return l < r
            if op == "<=":
                return l <= r
            if op == ">":
                return l > r
            if op == ">=":
                return l >= r
            if op == "and":
                return self.truthy(l) and self.truthy(r)
            if op == "or":
                return self.truthy(l) or self.truthy(r)
            if op == "in":
                try:
                    return l in r
                except Exception as e:
                    raise RuntimeErrorEL(f"Membership error: {e}")
            if op == 'attr':
                # attribute access: left must be module dict
                if not isinstance(l, dict):
                    raise RuntimeErrorEL("Left side of '.' must be a module (dict)")
                attr_name = r
                if attr_name not in l:
                    raise RuntimeErrorEL(f"Attribute '{attr_name}' not found")
                return l[attr_name]
            raise RuntimeErrorEL(f"Unknown binary operator {op}")
        # 'not in' is parsed as Unary('not', Binary('in')) and handled by the above branches
        if isinstance(expr, Call):
            cal = self.eval_expr(expr.callee)
            if isinstance(expr, Call):
                base_positionals: List[Any] = []
                star_items_lists: List[List[Any]] = []
                # Evaluate star args first into lists in order
                for sa in getattr(expr, 'star_args', []) or []:
                    seq_val = self.eval_expr(sa)
                    if seq_val is None or not hasattr(seq_val, '__iter__'):
                        raise RuntimeErrorEL("Object after * is not iterable")
                    star_items_lists.append(list(cast(Iterable[Any], seq_val)))
                star_iter = iter(star_items_lists)
                from .ast_nodes import Var as _Var
                for a in expr.args:
                    if isinstance(a, _Var) and a.name == "__STAR_SENTINEL__":
                        items = next(star_iter, [])
                        base_positionals.extend(items)
                    else:
                        base_positionals.append(self.eval_expr(a))
                positional = base_positionals
                kw_evaluated: Dict[str, Any] = {}
                for name, aexpr in expr.kw_args:
                    if name in kw_evaluated:
                        raise RuntimeErrorEL(f"Duplicate keyword argument '{name}'")
                    kw_evaluated[name] = self.eval_expr(aexpr)
                # kw ** unpack
                for ksa in getattr(expr, 'kw_star_args', []) or []:
                    mapping = self.eval_expr(ksa)
                    if not isinstance(mapping, dict):
                        raise RuntimeErrorEL("Object after ** is not a dict")
                    for k, v in mapping.items():
                        if k in kw_evaluated:
                            raise RuntimeErrorEL(f"Duplicate keyword '{k}' in ** unpacking")
                        kw_evaluated[k] = v
                if isinstance(cal, Function):
                    if kw_evaluated:
                        # Map remaining defined params (respecting current positional length)
                        param_index = len(positional)
                        while param_index < len(cal.params):
                            name = cal.params[param_index]
                            if name in kw_evaluated:
                                positional.append(kw_evaluated.pop(name))
                            param_index += 1
                        if kw_evaluated:
                            # Remaining keywords either captured by **kwvar or invalid
                            if getattr(cal, 'kwvar', None):
                                setattr(cal, '_pending_kw_capture', kw_evaluated)
                                kw_evaluated = {}
                            else:
                                unexpected = ", ".join(kw_evaluated.keys())
                                raise RuntimeErrorEL(f"Unexpected keyword args: {unexpected}")
                    if getattr(cal, 'vararg', None):
                        setattr(cal, 'vararg', getattr(cal, 'vararg'))
                    # Push frame
                    fn_name = cal.name or '<lambda>'
                    call_line = getattr(expr, 'line', 0)
                    self.call_stack.append((fn_name, call_line, self.current_file_name))
                    try:
                        return cal(self, positional)
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(RuntimeErrorEL(str(e)))
                    finally:
                        self.call_stack.pop()
                # BuiltinFunction support
                if isinstance(cal, BuiltinFunction):
                    if kw_evaluated:
                        setattr(cal, '_pending_kw_capture', kw_evaluated)
                    try:
                        return cal(self, positional)
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(RuntimeErrorEL(str(e)))
                # EL class construction: call with interpreter and evaluated args
                from .interpreter import ELClass as _ELClass  # type: ignore
                if isinstance(cal, _ELClass):
                    try:
                        return cal(self, positional)
                    except RuntimeErrorEL as e:
                        raise self._augment_error(e)
                    except Exception as e:
                        raise self._augment_error(RuntimeErrorEL(str(e)))
                if callable(cal):
                    if kw_evaluated:
                        try:
                            return cal(*positional, **kw_evaluated)  # type: ignore
                        except Exception as e:
                            raise self._augment_error(RuntimeErrorEL(str(e)))
                    try:
                        return cal(*positional)
                    except Exception as e:
                        raise self._augment_error(RuntimeErrorEL(str(e)))
                # ELClass call constructs instance
                if isinstance(cal, ELClass):
                    try:
                        return cal(self, positional)
                    except Exception as e:
                        raise self._augment_error(RuntimeErrorEL(str(e)))
                raise RuntimeErrorEL("Attempted to call non-function")
        if isinstance(expr, Index):
            seq = self.eval_expr(expr.sequence)
            idx = self.eval_expr(expr.index)
            try:
                return seq[idx]
            except Exception as e:
                raise RuntimeErrorEL(f"Indexing error: {e}")
        if isinstance(expr, SliceExpr):
            seq = self.eval_expr(expr.sequence)
            start = self.eval_expr(expr.start) if expr.start is not None else None
            end = self.eval_expr(expr.end) if expr.end is not None else None
            step = self.eval_expr(expr.step) if expr.step is not None else None
            try:
                return seq[slice(start, end, step)]
            except Exception as e:
                raise RuntimeErrorEL(f"Slice error: {e}")
        if isinstance(expr, ListLiteral):
            return [self.eval_expr(e) for e in expr.elements]
        if isinstance(expr, InterpString):
            out_parts: list[str] = []
            for part in expr.parts:
                val = self.eval_expr(part)
                out_parts.append(str(val))
            return "".join(out_parts)
        if isinstance(expr, ListComprehension):
            def run_lclauses(idx: int) -> List[Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(expr.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: List[Any] = []
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(expr.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if expr.condition is not None and not self.truthy(self.eval_expr(expr.condition)):
                                continue
                            if len(expr.extra_clauses) > 0:
                                out.extend(run_lclauses(0))
                            else:
                                out.append(self.eval_expr(expr.expr))
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = expr.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: List[Any] = []
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(expr.extra_clauses):
                                out.extend(run_lclauses(idx + 1))
                            else:
                                out.append(self.eval_expr(expr.expr))
                        finally:
                            self.env = prev_env
                    return out

            return run_lclauses(-1)
        if isinstance(expr, DictComprehension):
            def run_dclauses(idx: int) -> Dict[Any, Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(expr.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: Dict[Any, Any] = {}
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(expr.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if expr.condition is not None and not self.truthy(self.eval_expr(expr.condition)):
                                continue
                            if len(expr.extra_clauses) > 0:
                                nested = run_dclauses(0)
                                out.update(nested)
                            else:
                                k = self.eval_expr(expr.key)
                                out[k] = self.eval_expr(expr.value)
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = expr.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: Dict[Any, Any] = {}
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(expr.extra_clauses):
                                nested = run_dclauses(idx + 1)
                                out.update(nested)
                            else:
                                k = self.eval_expr(expr.key)
                                out[k] = self.eval_expr(expr.value)
                        finally:
                            self.env = prev_env
                    return out

            return run_dclauses(-1)
        if isinstance(expr, SetComprehension):
            def run_sclauses(idx: int) -> set[Any]:
                if idx == -1:
                    iterable_val = self.eval_expr(expr.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: set[Any] = set()
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(expr.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if expr.condition is not None and not self.truthy(self.eval_expr(expr.condition)):
                                continue
                            if len(expr.extra_clauses) > 0:
                                out |= run_sclauses(0)
                            else:
                                out.add(self.eval_expr(expr.expr))
                        finally:
                            self.env = prev_env
                    return out
                else:
                    clause = expr.extra_clauses[idx]
                    iterable_val = self.eval_expr(clause.iterable)
                    if iterable_val is None or not hasattr(iterable_val, '__iter__'):
                        raise RuntimeErrorEL("Object is not iterable")
                    out: set[Any] = set()
                    for v in cast(Iterable[Any], iterable_val):
                        loop_env = Env(self.env)
                        loop_env.define(clause.var, v)
                        prev_env = self.env
                        try:
                            self.env = loop_env
                            if clause.condition is not None and not self.truthy(self.eval_expr(clause.condition)):
                                continue
                            if idx + 1 < len(expr.extra_clauses):
                                out |= run_sclauses(idx + 1)
                            else:
                                out.add(self.eval_expr(expr.expr))
                        finally:
                            self.env = prev_env
                    return out

            return run_sclauses(-1)
        if isinstance(expr, DictLiteral):
            return {self.eval_expr(k): self.eval_expr(v) for k, v in expr.entries}
        if isinstance(expr, SetLiteral):
            return {self.eval_expr(e) for e in expr.elements}
        if isinstance(expr, TupleLiteral):
            return tuple(self.eval_expr(e) for e in expr.elements)
        raise RuntimeErrorEL(f"Unknown expression {expr}")

    @staticmethod
    def truthy(v: Any) -> bool:
        return bool(v)

    def _augment_error(self, err: RuntimeErrorEL) -> RuntimeErrorEL:
        # If already has traceback text, avoid duplicating
        if len(err.args) > 0 and '\nTraceback (most recent call last):' in err.args[0]:
            return err
        tb_lines = ["Traceback (most recent call last):"]
        for name, line, file in self.call_stack:
            if line:
                tb_lines.append(f"  File {file}, in {name} (line {line})")
            else:
                tb_lines.append(f"  File {file}, in {name}")
        # If no call frames (top-level), include current file and last stmt line
        if not self.call_stack:
            if self.last_stmt_line:
                tb_lines.append(f"  File {self.current_file_name}, in <module> (line {self.last_stmt_line})")
            else:
                tb_lines.append(f"  File {self.current_file_name}, in <module>")
        # Optionally include a simple code frame for the current file/line
        codeframe: list[str] = []
        line_no = self.last_stmt_line
        file = self.current_file_name
        if line_no and isinstance(file, str) and file not in ("<script>", "<stdin>"):
            try:
                src_lines = self._source_line_cache.get(file)
                if src_lines is None:
                    with open(file, 'r', encoding='utf-8') as f:
                        src_lines = f.read().splitlines()
                        self._source_line_cache[file] = src_lines
                # Show +/- 1 line of context
                start = max(1, line_no - 1)
                end = min(len(src_lines), line_no + 1)
                for i in range(start, end + 1):
                    prefix = '>' if i == line_no else ' '
                    # Guard for 1-based index
                    text = src_lines[i-1] if 1 <= i <= len(src_lines) else ''
                    codeframe.append(f"{prefix} {i:4d} | {text}")
            except Exception:
                pass
        msg = err.args[0] if err.args else "Runtime error"
        parts = tb_lines
        if codeframe:
            parts.append("")
            parts.extend(codeframe)
        parts.append(msg)
        new_msg = "\n".join(parts)
        return RuntimeErrorEL(new_msg)

    # Pattern binding for nested destructuring
    def _bind_pattern(self, pattern, value):
        from .ast_nodes import TupleLiteral, Var, StarPattern
        if isinstance(pattern, Var):
            self.env.assign(pattern.name, value)
            return
        if isinstance(pattern, TupleLiteral):
            if not isinstance(value, (list, tuple)):
                raise RuntimeErrorEL("Destructuring arity mismatch (non-sequence)")
            # Support single star pattern *rest
            star_indices = [i for i,e in enumerate(pattern.elements) if isinstance(e, StarPattern)]
            if len(star_indices) > 1:
                raise RuntimeErrorEL("Multiple * in pattern not allowed")
            if star_indices:
                star_i = star_indices[0]
                pre = pattern.elements[:star_i]
                post = pattern.elements[star_i+1:]
                if len(value) < len(pre)+len(post):
                    raise RuntimeErrorEL("Destructuring arity mismatch")
                # bind pre
                for sub_pat, sub_val in zip(pre, value[:len(pre)]):
                    self._bind_pattern(sub_pat, sub_val)
                # bind star
                star_pat = pattern.elements[star_i]
                rest_count = len(value) - len(pre) - len(post)
                rest_vals = list(value[len(pre):len(pre)+rest_count])
                # star_pat is a StarPattern; guard for clarity
                if isinstance(star_pat, StarPattern):
                    self.env.assign(star_pat.name, rest_vals)
                else:
                    raise RuntimeErrorEL("Invalid star pattern")
                # bind post
                tail_vals = value[len(pre)+rest_count:]
                for sub_pat, sub_val in zip(post, tail_vals):
                    self._bind_pattern(sub_pat, sub_val)
            else:
                if len(pattern.elements) != len(value):
                    raise RuntimeErrorEL("Destructuring arity mismatch")
                for sub_pat, sub_val in zip(pattern.elements, value):
                    self._bind_pattern(sub_pat, sub_val)
            return
        raise RuntimeErrorEL("Invalid destructuring pattern")

    # Module loading
    def load_module(self, name: str) -> dict:
        if name in self.module_cache:
            return self.module_cache[name]
        import os
        # Support dotted modules: pkg.mod -> base/pkg/mod.el or base/pkg/mod/__init__.el
        parts = name.split('.')
        path_found = None
        base_found = None
        for base in self.module_search_path:
            pkg_path = os.path.join(base, *parts)
            file_cand = pkg_path + '.el'
            if os.path.isfile(file_cand):
                path_found = file_cand
                base_found = base
                break
            init_cand = os.path.join(pkg_path, '__init__.el')
            if os.path.isfile(init_cand):
                path_found = init_cand
                base_found = base
                break
        if path_found is None:
            # Include the search paths to aid debugging and a hint for adding paths
            searched = '; '.join(os.path.abspath(p) for p in self.module_search_path)
            raise RuntimeErrorEL(
                f"Module '{name}' not found. Searched: {searched}. "
                f"Hint: add a directory with -I or set EL_PATH to include additional module paths."
            )
        # Ensure parent packages exist in cache and are linked
        if len(parts) > 1 and base_found is not None:
            parent_name_prev = None
            for i in range(1, len(parts)):
                pname = '.'.join(parts[:i])
                if pname not in self.module_cache:
                    p_dir = os.path.join(base_found, *parts[:i])
                    p_init = os.path.join(p_dir, '__init__.el')
                    if os.path.isfile(p_init):
                        # load actual package
                        self.load_module(pname)
                    else:
                        # create namespace-like package
                        self.module_cache[pname] = {'__name__': pname}
                if parent_name_prev is not None:
                    parent_obj = self.module_cache[parent_name_prev]
                    parent_obj[parts[i-1]] = self.module_cache[pname]
                parent_name_prev = pname
        # Pre-register module placeholder so relative imports during init can resolve current module
        module_dict: dict[str, Any] = {'__name__': name, '__file__': path_found}
        if os.path.basename(path_found) == '__init__.el':
            module_dict['__path__'] = os.path.dirname(path_found)
        self.module_cache[name] = module_dict
        # Link this module into its immediate parent package early
        if len(parts) > 1:
            parent_name = '.'.join(parts[:-1])
            if parent_name in self.module_cache:
                self.module_cache[parent_name][parts[-1]] = module_dict
        with open(path_found, 'r', encoding='utf-8') as f:
            source = f.read()
        from .lexer import Lexer
        from .parser import Parser
        # Attempt AST cache first (unless disabled)
        try:
            from .cli import VERSION as _EL_VER  # reuse CLI version string
        except Exception:
            _EL_VER = "0"
        try:
            from .cache import load_ast_from_cache, write_ast_cache
        except Exception:
            load_ast_from_cache = None  # type: ignore
            write_ast_cache = None  # type: ignore
        src_path = Path(path_found)
        prog = None
        # Check runtime toggle and environment override
        import os as _os
        _disable_env = (_os.getenv('EL_DISABLE_AST_CACHE') or '').strip().lower()
        _env_disabled = _disable_env in ('1', 'true', 'yes', 'on')
        _cache_allowed = (self.enable_ast_cache and not _env_disabled)
        if _cache_allowed and load_ast_from_cache is not None:
            cached = load_ast_from_cache(src_path, _EL_VER)
            if cached is not None:
                prog = cached
        if prog is None:
            toks = Lexer(source).lex()
            prog = Parser(toks).parse()
            # Only write cache when allowed
            if _cache_allowed and write_ast_cache is not None:
                try:
                    write_ast_cache(src_path, _EL_VER, prog)
                except Exception:
                    pass
        # New interpreter instance for module to isolate globals but share cache
        mod_interp = Interpreter()
        mod_interp.module_cache = self.module_cache
        mod_interp.module_search_path = self.module_search_path
        mod_interp.current_file_name = path_found
        mod_interp.exec(prog)
        # Collect exports: all names in module global env not starting with '_'
        exports = {k: v for k, v in mod_interp.env.values.items() if not k.startswith('_')}
        # Update module dict in place to preserve references and metadata
        module_dict.update(exports)
        return module_dict

    # Pattern matching helpers
    def _match_pattern(self, pat: PatternNode, value: Any, env: "Env") -> bool:
        if isinstance(pat, WildcardPattern):
            return True
        # ClassPattern: match instances of a class by name and bind attributes by position
        from .ast_nodes import ClassPattern as _ClassPattern  # local import to avoid circulars
        if isinstance(pat, _ClassPattern):
            from .interpreter import ELInstance as _ELI
            if not isinstance(value, _ELI):
                return False
            # match by class name (including inheritance)
            cur = value.cls
            matches = False
            while cur is not None:
                if cur.name == pat.name:
                    matches = True
                    break
                cur = cur.base
            if not matches:
                return False
            # First, match and bind keyword attributes by name exactly
            for key, subpat in getattr(pat, 'kwargs', []) or []:
                try:
                    val = value.get_attr(key)
                except RuntimeErrorEL:
                    return False
                if not self._match_pattern(subpat, val, env):
                    return False
            # Bind positional attributes in order; require the attributes to exist
            for idx, subpat in enumerate(pat.args):
                # Try attribute names x, y, z or arg0, arg1 style? We'll use positional fields x,y,z then fallback to arg{idx}
                candidates = []
                # Common Pythonic convention: x, y, z for 2D/3D points, else "arg{idx}"
                if idx == 0:
                    candidates = ['x', 'arg0']
                elif idx == 1:
                    candidates = ['y', 'arg1']
                elif idx == 2:
                    candidates = ['z', 'arg2']
                else:
                    candidates = [f'arg{idx}']
                found = False
                for name in candidates:
                    try:
                        val = value.get_attr(name)
                        if self._match_pattern(subpat, val, env):
                            found = True
                            break
                    except RuntimeErrorEL:
                        continue
                if not found:
                    return False
            return True
        if isinstance(pat, OrPattern):
            for opt in pat.options:
                # copy env to avoid leaking partial bindings on failure
                temp = Env(env.parent)
                temp.values = dict(env.values)
                if self._match_pattern(opt, value, temp):
                    env.values.update(temp.values)
                    return True
            return False
        if isinstance(pat, LiteralPattern):
            return value == pat.value
        if isinstance(pat, VarPattern):
            env.define(pat.name, value)
            return True
        if isinstance(pat, TuplePattern):
            if not isinstance(value, (list, tuple)):
                return False
            # support a single StarRestPattern capturing middle elements
            star_indices = [i for i,e in enumerate(pat.elements) if isinstance(e, StarRestPattern)]
            if star_indices:
                if len(star_indices) > 1:
                    return False
                idx = star_indices[0]
                pre = pat.elements[:idx]
                post = pat.elements[idx+1:]
                if len(value) < len(pre)+len(post):
                    return False
                # bind pre
                for p2, v2 in zip(pre, value[:len(pre)]):
                    if not self._match_pattern(p2, v2, env):
                        return False
                rest_count = len(value) - len(pre) - len(post)
                rest_node = pat.elements[idx]
                if isinstance(rest_node, StarRestPattern):
                    env.define(rest_node.name, list(value[len(pre):len(pre)+rest_count]))
                else:
                    return False
                tail_vals = value[len(pre)+rest_count:]
                for p2, v2 in zip(post, tail_vals):
                    if not self._match_pattern(p2, v2, env):
                        return False
                return True
            else:
                if len(pat.elements) != len(value):
                    return False
                for p2, v2 in zip(pat.elements, value):
                    if not self._match_pattern(p2, v2, env):
                        return False
                return True
        if isinstance(pat, DictPattern):
            if not isinstance(value, dict):
                return False
            for key, p in pat.entries:
                if key not in value:
                    return False
                if not self._match_pattern(p, value[key], env):
                    return False
            return True
        return False
