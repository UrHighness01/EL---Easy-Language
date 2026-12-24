from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import os
import sys

from .lexer import Lexer, LexError
from .parser import Parser, ParseError
from .interpreter import Interpreter, RuntimeErrorEL, UserExceptionEL
from .optimizer import optimize_block


def handle_run(ns, cfg: Dict[str, Any], provided_args: list[str], version: str) -> None:
    """Handle the 'run' command for both interp and vm engines.

    Preserves config/CLI precedence and behavior from the monolithic CLI.
    """
    run_file = getattr(ns, 'file', None) or (ns.paths[0] if getattr(ns, 'paths', None) else None)
    if not run_file:
        print("Usage: el run <file>", file=sys.stderr)
        sys.exit(2)
    path = Path(run_file)
    try:
        src = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    try:
        tokens = Lexer(src).lex()
        program = Parser(tokens).parse()
        # Allow config default for run.opt when flag not provided
        if (not ns.opt) and (cfg.get('run', {}).get('opt', False)) and ('--opt' not in provided_args):
            ns.opt = True
        if ns.opt:
            lims = cfg.get('opt', {}) if isinstance(cfg.get('opt', {}), dict) else {}
            try:
                program = optimize_block(program, **lims)
            except TypeError:
                program = optimize_block(program)
        # Combine debugger scripted commands from inline flag and file, if provided
        dbg_cmds_combined: str | None = None
        try:
            cmds_inline = getattr(ns, 'debug_commands', None)
        except Exception:
            cmds_inline = None
        try:
            cmds_file = getattr(ns, 'debug_commands_file', None)
        except Exception:
            cmds_file = None
        if cmds_file:
            try:
                file_text = Path(cmds_file).read_text(encoding='utf-8').strip()
            except Exception:
                file_text = ""
            if file_text:
                dbg_cmds_combined = file_text
        if cmds_inline and str(cmds_inline).strip():
            dbg_cmds_combined = (dbg_cmds_combined + ';' if dbg_cmds_combined else '') + str(cmds_inline).strip()

        if ns.engine == "interp":
            interp = Interpreter()
            # Configure debugger from CLI flags
            try:
                dbg_enabled = bool(getattr(ns, 'debug', False))
            except Exception:
                dbg_enabled = False
            if dbg_enabled or getattr(ns, 'breakpoints', None) or dbg_cmds_combined:
                try:
                    # If commands are provided or explicit breakpoints are set, avoid pausing at start by default
                    pause_at_start = not (dbg_cmds_combined or getattr(ns, 'breakpoints', None))
                    interp.debug_enable(pause_at_start=pause_at_start)
                except Exception:
                    pass
                # Enable JSON events if requested
                try:
                    if getattr(ns, 'debug_json', False):
                        setattr(interp, '_dbg_json', True)
                        setattr(interp, '_dbg_event_seq', 0)
                        # Optional verbose JSON: include frames/locals
                        if getattr(ns, 'debug_json_verbose', False):
                            setattr(interp, '_dbg_json_verbose', True)
                        # Optional JSON path normalization (CLI flag wins; else fall back to env var)
                        try:
                            _paths_mode = getattr(ns, 'debug_json_paths', None)
                        except Exception:
                            _paths_mode = None
                        if isinstance(_paths_mode, str) and _paths_mode in ("native","posix"):
                            setattr(interp, '_dbg_json_paths', _paths_mode)
                        else:
                            env_mode = (os.getenv('EL_DEBUG_JSON_PATHS') or '').strip().lower()
                            if env_mode in ("native","posix"):
                                setattr(interp, '_dbg_json_paths', env_mode)
                        # Optional tee to file for JSON pause events
                        try:
                            dbg_out = getattr(ns, 'debug_json_out', None)
                        except Exception:
                            dbg_out = None
                        if isinstance(dbg_out, str) and dbg_out.strip():
                            setattr(interp, '_dbg_json_out', str(dbg_out))
                except Exception:
                    pass
                # Parse breakpoints: allow multiple --break and comma/semicolon separated entries
                bp_specs: list[str] = []
                if getattr(ns, 'breakpoints', None):
                    import re as _re
                    for spec in ns.breakpoints:
                        if not spec:
                            continue
                        parts = [x.strip() for x in _re.split(r'[;,]+', str(spec)) if x and x.strip()]
                        bp_specs.extend(parts)
                # Also pre-extract any 'b <spec>' from --debug-commands so breakpoints exist before run
                if dbg_cmds_combined:
                    import re as _re
                    # split into tokens by ; or , and scan for leading 'b '
                    toks = [x.strip() for x in _re.split(r'[;,]+', str(dbg_cmds_combined)) if x and x.strip()]
                    for t in toks:
                        tl = t.lower()
                        if tl.startswith('b '):
                            bp_specs.append(t[2:].strip())
                if bp_specs:
                    cur_file = str(path)
                    interp.debug_set_breakpoints(_parse_breakpoints(bp_specs, cur_file))
                # Parse debug commands (non-interactive)
                if dbg_cmds_combined:
                    try:
                        interp.debug_feed_commands(dbg_cmds_combined)
                    except Exception:
                        pass
            # Configure AST cache toggle from env/config
            try:
                cache_cfg = cfg.get('cache', {}) if isinstance(cfg.get('cache', {}), dict) else {}
            except Exception:
                cache_cfg = {}
            # Default enabled unless explicitly disabled
            if 'enable' in cache_cfg:
                interp.enable_ast_cache = bool(cache_cfg.get('enable'))
            if 'disable' in cache_cfg and bool(cache_cfg.get('disable')):
                interp.enable_ast_cache = False
            _disable_env = (os.getenv('EL_DISABLE_AST_CACHE') or '').strip().lower()
            _env_disabled = _disable_env in ('1', 'true', 'yes', 'on')
            if _env_disabled:
                interp.enable_ast_cache = False
            if not _env_disabled:
                if getattr(ns, 'no_ast_cache', False):
                    interp.enable_ast_cache = False
                elif getattr(ns, 'ast_cache', False):
                    interp.enable_ast_cache = True
            # Module search path from env/CLI
            el_path = os.getenv('EL_PATH')
            if el_path:
                interp.module_search_path.extend([p for p in el_path.split(os.pathsep) if p])
            if ns.path:
                for p in ns.path:
                    if p and p not in interp.module_search_path:
                        interp.module_search_path.append(p)
            interp.current_file_name = str(path)
            interp.exec(program)
        else:
            # VM path
            from .compiler import compile_to_chunk
            from .vm import VM
            from .disasm import (
                disassemble,
                disassemble_with_constants,
                disassemble_colored,
                disassemble_with_constants_colored,
            )
            from .ir_opt import peephole

            # Determine VM bytecode cache policy: env > CLI > config
            bc_enabled_default = True
            try:
                bc_cfg = cfg.get('cache', {}) if isinstance(cfg.get('cache', {}), dict) else {}
            except Exception:
                bc_cfg = {}
            if 'bc_enable' in bc_cfg:
                bc_enabled_default = bool(bc_cfg.get('bc_enable'))
            if 'bc_disable' in bc_cfg and bool(bc_cfg.get('bc_disable')):
                bc_enabled_default = False
            _bc_disable_env = (os.getenv('EL_DISABLE_BC_CACHE') or '').strip().lower()
            _bc_env_disabled = _bc_disable_env in ('1','true','yes','on')
            use_bc_cache = (not _bc_env_disabled) and bc_enabled_default
            if not _bc_env_disabled:
                if getattr(ns, 'no_bc_cache', False):
                    use_bc_cache = False
                elif getattr(ns, 'bc_cache', False):
                    use_bc_cache = True

            # Load or compile
            chunk = None
            loaded_from_cache = False
            _load_chunk_from_cache = None  # type: ignore[assignment]
            _write_chunk_cache = None  # type: ignore[assignment]
            if use_bc_cache:
                _EL_VER = version or "0"
                try:
                    from .cache import load_chunk_from_cache as _load_chunk_from_cache, write_chunk_cache as _write_chunk_cache
                except Exception:
                    _load_chunk_from_cache = None  # type: ignore
                    _write_chunk_cache = None  # type: ignore
                if _load_chunk_from_cache is not None:
                    chunk = _load_chunk_from_cache(path, _EL_VER)
                    if chunk is not None:
                        loaded_from_cache = True
            if chunk is None:
                chunk = compile_to_chunk(program)
            # Attach source file path to chunk for debugger/trace metadata
            try:
                setattr(chunk, 'name', str(path.resolve()))
            except Exception:
                pass
            # If we compiled (not loaded) and cache is enabled, write it
            if (not loaded_from_cache) and use_bc_cache and (_write_chunk_cache is not None):
                _EL_VER2 = version or "0"
                try:
                    _write_chunk_cache(path, _EL_VER2, chunk)
                except Exception:
                    pass

            # Optional IR optimizer
            ir_cfg = cfg.get('opt', {}).get('ir', None)
            if (ns.ir_opt or (isinstance(ir_cfg, bool) and ir_cfg)) and not ns.disasm:
                peephole(chunk)

            # Disassembly
            if ns.disasm:
                try:
                    from . import disasm as _dis
                    _dis.SHOW_LEGEND = bool(cfg.get('disasm', {}).get('legend', False))
                    rl = cfg.get('disasm', {}).get('repr_limit', None)
                    _dis.REPR_LIMIT = (int(rl) if rl is not None else None)
                    loc_cfg = cfg.get('disasm', {}).get('loc', None)
                    if isinstance(loc_cfg, bool):
                        _dis.SHOW_LOC = bool(loc_cfg)
                    elif isinstance(loc_cfg, str):
                        lo = loc_cfg.lower()
                        if lo in ('show', 'true', 'yes', 'on'):
                            _dis.SHOW_LOC = True
                        elif lo in ('hide', 'false', 'no', 'off'):
                            _dis.SHOW_LOC = False
                    try:
                        style_cfg = cfg.get('disasm', {}).get('style')
                        if isinstance(style_cfg, str) and style_cfg:
                            _dis.set_style(style_cfg)
                    except Exception:
                        pass
                    try:
                        cols = cfg.get('disasm', {}).get('columns')
                        if isinstance(cols, bool):
                            _dis.COLUMNS_MODE = cols
                        blocks = cfg.get('disasm', {}).get('blocks')
                        if isinstance(blocks, bool):
                            _dis.BLOCKS_VIEW = blocks
                    except Exception:
                        pass
                    if getattr(ns, 'disasm_legend', False):
                        _dis.SHOW_LEGEND = True
                    if getattr(ns, 'disasm_repr_limit', None) is not None:
                        try:
                            _dis.REPR_LIMIT = int(ns.disasm_repr_limit)
                        except Exception:
                            _dis.REPR_LIMIT = None
                    if getattr(ns, 'disasm_loc', None) is not None:
                        _dis.SHOW_LOC = (ns.disasm_loc == 'show')
                    if getattr(ns, 'disasm_style', None):
                        try:
                            _dis.set_style(ns.disasm_style)
                        except Exception:
                            pass
                    if getattr(ns, 'disasm_columns', False):
                        _dis.COLUMNS_MODE = True
                    if getattr(ns, 'disasm_blocks', False):
                        _dis.BLOCKS_VIEW = True
                    if getattr(ns, 'disasm_no_columns', False):
                        _dis.COLUMNS_MODE = False
                    if getattr(ns, 'disasm_no_blocks', False):
                        _dis.BLOCKS_VIEW = False
                except Exception:
                    pass

                has_color_flag = ('--disasm-color' in provided_args) or ('--disasm-no-color' in provided_args)
                if has_color_flag:
                    use_color = bool(getattr(ns, 'disasm_color', False)) and (not getattr(ns, 'disasm_no_color', False))
                else:
                    dcolor = None
                    try:
                        dcolor = cfg.get('disasm', {}).get('color')
                    except Exception:
                        dcolor = None
                    if dcolor in ('always', 'never', 'auto'):
                        if dcolor == 'always':
                            use_color = True
                        elif dcolor == 'never':
                            use_color = False
                        else:
                            try:
                                use_color = sys.stdout.isatty()
                            except Exception:
                                use_color = False
                    else:
                        try:
                            use_color = sys.stdout.isatty()
                        except Exception:
                            use_color = False
                if getattr(ns, 'disasm_no_color', False):
                    use_color = False
                if getattr(ns, 'disasm_consts', False):
                    out_text = disassemble_with_constants_colored(chunk) if use_color else disassemble_with_constants(chunk)
                else:
                    out_text = disassemble_colored(chunk) if use_color else disassemble(chunk)
                dis_out = getattr(ns, 'disasm_out', None)
                if not dis_out:
                    try:
                        cfg_out = cfg.get('disasm', {}).get('out')
                        if isinstance(cfg_out, str) and cfg_out:
                            dis_out = cfg_out
                    except Exception:
                        dis_out = None
                if dis_out:
                    try:
                        Path(dis_out).write_text(out_text, encoding='utf-8')
                    except Exception:
                        print(out_text)
                else:
                    print(out_text)

            # Configure default tracing options from config
            try:
                tr_cfg = cfg.get('trace', {}) if isinstance(cfg.get('trace', {}), dict) else {}
            except Exception:
                tr_cfg = {}
            def _cli_has(flag: str) -> bool:
                return flag in provided_args
            if (not _cli_has('--trace')) and (not getattr(ns, 'no_trace', False)) and bool(tr_cfg.get('enable', False)):
                setattr(ns, 'trace', True)

            # Prepare VM profiling and trace kwargs
            try:
                pr_cfg = cfg.get('profile', {}) if isinstance(cfg.get('profile', {}), dict) else {}
            except Exception:
                pr_cfg = {}
            prof_enabled = False
            if getattr(ns, 'no_profile_vm', False):
                prof_enabled = False
            elif getattr(ns, 'profile_vm', False):
                prof_enabled = True
            else:
                try:
                    prof_enabled = bool(pr_cfg.get('enable', False))
                except Exception:
                    prof_enabled = False

            def _pick(cli_value, cli_flag: str | None, cfg_key: str, coerce=None, default=None):
                if cli_flag and _cli_has(cli_flag):
                    val = cli_value
                else:
                    val = pr_cfg.get(cfg_key, default)
                if coerce is not None and val is not None:
                    try:
                        return coerce(val)
                    except Exception:
                        return default
                return val

            vm_kwargs: dict[str, Any] = {}
            # Trace mapping (config defaults, CLI override via flags)
            vm_kwargs['trace'] = bool(getattr(ns, 'trace', False))
            def _tpick(cli_value, cli_flag: str | None, key: str, default=None, coerce=None):
                try:
                    tr_cfg_full = cfg.get('trace', {}) if isinstance(cfg.get('trace', {}), dict) else {}
                except Exception:
                    tr_cfg_full = {}
                if cli_flag and _cli_has(cli_flag):
                    val = cli_value
                else:
                    val = tr_cfg_full.get(key, default)
                if coerce is not None and val is not None:
                    try:
                        return coerce(val)
                    except Exception:
                        return default
                return val

            vm_kwargs['trace_verbose'] = bool(_tpick(getattr(ns, 'trace_verbose', False), '--trace-verbose', 'verbose', False, lambda v: bool(v)))
            vm_kwargs['trace_locals'] = bool(_tpick(getattr(ns, 'trace_locals', False), '--trace-locals', 'locals', False, lambda v: bool(v)))
            vm_kwargs['trace_upvalues'] = bool(_tpick(getattr(ns, 'trace_upvalues', False), '--trace-upvalues', 'upvalues', False, lambda v: bool(v)))
            vm_kwargs['trace_upvalues_names'] = bool(_tpick(getattr(ns, 'trace_upvalues_names', False), '--trace-upvalues-names', 'upvalues_names', False, lambda v: bool(v)))
            vm_kwargs['trace_repr_limit'] = _tpick(getattr(ns, 'trace_repr_limit', None), '--trace-repr-limit', 'repr_limit', None, lambda v: int(v) if v is not None else None)
            vm_kwargs['trace_every'] = _tpick(getattr(ns, 'trace_every', None), '--trace-every', 'every', None, lambda v: (int(v) if int(v) > 0 else None) if v is not None else None)
            vm_kwargs['trace_every_ms'] = _tpick(getattr(ns, 'trace_every_ms', None), '--trace-every-ms', 'every_ms', None, lambda v: (int(v) if int(v) > 0 else None) if v is not None else None)
            vm_kwargs['trace_labels'] = bool(_tpick(getattr(ns, 'trace_labels', False), '--trace-labels', 'labels', False, lambda v: bool(v)))
            vm_kwargs['trace_src'] = bool(_tpick(getattr(ns, 'trace_src', False), '--trace-src', 'src', False, lambda v: bool(v)))
            vm_kwargs['trace_json'] = bool(_tpick(getattr(ns, 'trace_json', False), '--trace-json', 'json', False, lambda v: bool(v)))
            vm_kwargs['trace_json_lite'] = bool(_tpick(getattr(ns, 'trace_json_lite', False), '--trace-json-lite', 'json_lite', False, lambda v: bool(v)))
            vm_kwargs['trace_out'] = _tpick(getattr(ns, 'trace_out', None), '--trace-out', 'out', None, lambda v: str(v) if v is not None else None)
            vm_kwargs['trace_gzip'] = bool(_tpick(getattr(ns, 'trace_gzip', False), '--trace-gzip', 'gzip', False, lambda v: bool(v)))
            vm_kwargs['trace_max_bytes'] = _tpick(getattr(ns, 'trace_max_bytes', None), '--trace-max-bytes', 'max_bytes', None, lambda v: (int(v) if int(v) > 0 else None) if v is not None else None)
            vm_kwargs['trace_rotate_keep'] = _tpick(getattr(ns, 'trace_rotate_keep', None), '--trace-rotate-keep', 'rotate_keep', None, lambda v: int(v) if v is not None else None)
            vm_kwargs['trace_rotate_interval'] = _tpick(getattr(ns, 'trace_rotate_interval', None), '--trace-rotate-interval', 'rotate_interval', None, lambda v: str(v) if v is not None else None)
            vm_kwargs['trace_filter'] = _tpick(getattr(ns, 'trace_filter', None), '--trace-filter', 'filter', None, lambda v: str(v) if v is not None else None)
            vm_kwargs['trace_tag'] = _tpick(getattr(ns, 'trace_tag', None), '--trace-tag', 'tag', None, lambda v: str(v) if v is not None else None)
            vm_kwargs['trace_json_filter'] = _tpick(getattr(ns, 'trace_json_filter', None), '--trace-json-filter', 'json_filter', None, lambda v: str(v) if v is not None else None)

            # Profiling mapping
            vm_kwargs['profile'] = bool(prof_enabled)
            vm_kwargs['profile_json'] = bool(_pick(getattr(ns, 'profile_vm_json', False), '--profile-vm-json', 'json', coerce=lambda v: bool(v), default=False))
            vm_kwargs['profile_topn'] = _pick(getattr(ns, 'profile_vm_top', None), '--profile-vm-top', 'top', coerce=lambda v: int(v) if v is not None else None, default=None)
            vm_kwargs['profile_out'] = _pick(getattr(ns, 'profile_vm_out', None), '--profile-vm-out', 'out', coerce=lambda v: str(v) if v is not None else None, default=None)
            vm_kwargs['profile_categories'] = bool(_pick(getattr(ns, 'profile_vm_categories', False), '--profile-vm-categories', 'categories', coerce=lambda v: bool(v), default=False))
            vm_kwargs['profile_export'] = _pick(getattr(ns, 'profile_vm_export', None), '--profile-vm-export', 'export', coerce=lambda v: str(v) if v is not None else None, default=None)
            vm_kwargs['profile_export_out'] = _pick(getattr(ns, 'profile_vm_export_out', None), '--profile-vm-export-out', 'export_out', coerce=lambda v: str(v) if v is not None else None, default=None)
            vm_kwargs['profile_min_pct'] = _pick(getattr(ns, 'profile_vm_min_pct', None), '--profile-vm-min-pct', 'min_pct', coerce=lambda v: float(v) if v is not None else None, default=None)
            vm_kwargs['profile_min_count'] = _pick(getattr(ns, 'profile_vm_min_count', None), '--profile-vm-min-count', 'min_count', coerce=lambda v: int(v) if v is not None else None, default=None)
            vm_kwargs['profile_quiet_summary'] = bool(_pick(getattr(ns, 'profile_vm_quiet_summary', False), '--profile-vm-quiet-summary', 'quiet_summary', coerce=lambda v: bool(v), default=False))
            vm_kwargs['profile_sort'] = _pick(getattr(ns, 'profile_vm_sort', None), '--profile-vm-sort', 'sort', coerce=lambda v: str(v) if v is not None else None, default=None)
            vm_kwargs['profile_order'] = _pick(getattr(ns, 'profile_vm_order', None), '--profile-vm-order', 'order', coerce=lambda v: str(v) if v is not None else None, default=None)

            # Execute VM unless only disassembling was requested
            if not getattr(ns, 'disasm', False):
                try:
                    vm = VM(**vm_kwargs)
                    # Configure minimal VM debugger from CLI flags (non-interactive only)
                    try:
                        dbg_enabled = bool(getattr(ns, 'debug', False))
                    except Exception:
                        dbg_enabled = False
                    if dbg_enabled or getattr(ns, 'breakpoints', None) or dbg_cmds_combined:
                        try:
                            pause_at_start = not (dbg_cmds_combined or getattr(ns, 'breakpoints', None))
                            vm.debug_enable(pause_at_start=pause_at_start)
                        except Exception:
                            pass
                        # Enable JSON events if requested
                        try:
                            if getattr(ns, 'debug_json', False):
                                setattr(vm, '_dbg_json', True)
                                setattr(vm, '_dbg_event_seq', 0)
                                if getattr(ns, 'debug_json_verbose', False):
                                    setattr(vm, '_dbg_json_verbose', True)
                                # Optional: in JSON mode, allow reading commands from stdin at each pause when TTYs
                                try:
                                    if getattr(ns, 'debug_commands_wait', False):
                                        setattr(vm, '_dbg_json_wait_stdin', True)
                                except Exception:
                                    pass
                                # Optional: include named locals/upvalues in VM verbose JSON
                                if getattr(ns, 'debug_json_names', False):
                                    setattr(vm, '_dbg_json_names', True)
                                # Optional JSON path normalization (CLI flag wins; else fall back to env var)
                                try:
                                    _paths_mode2 = getattr(ns, 'debug_json_paths', None)
                                except Exception:
                                    _paths_mode2 = None
                                if isinstance(_paths_mode2, str) and _paths_mode2 in ("native","posix"):
                                    setattr(vm, '_dbg_json_paths', _paths_mode2)
                                else:
                                    env_mode2 = (os.getenv('EL_DEBUG_JSON_PATHS') or '').strip().lower()
                                    if env_mode2 in ("native","posix"):
                                        setattr(vm, '_dbg_json_paths', env_mode2)
                                # Optional tee to file for JSON pause events
                                try:
                                    dbg_out2 = getattr(ns, 'debug_json_out', None)
                                except Exception:
                                    dbg_out2 = None
                                if isinstance(dbg_out2, str) and dbg_out2.strip():
                                    setattr(vm, '_dbg_json_out', str(dbg_out2))
                        except Exception:
                            pass
                        # Parse breakpoints (same rules as interpreter)
                        bp_specs: list[str] = []
                        if getattr(ns, 'breakpoints', None):
                            import re as _re
                            for spec in ns.breakpoints:
                                if not spec:
                                    continue
                                parts = [x.strip() for x in _re.split(r'[;,]+', str(spec)) if x and x.strip()]
                                bp_specs.extend(parts)
                        if dbg_cmds_combined:
                            import re as _re
                            toks = [x.strip() for x in _re.split(r'[;,]+', str(dbg_cmds_combined)) if x and x.strip()]
                            for t in toks:
                                tl = t.lower()
                                if tl.startswith('b '):
                                    bp_specs.append(t[2:].strip())
                        if bp_specs:
                            cur_file = str(path.resolve())
                            vm.debug_set_breakpoints(_parse_breakpoints(bp_specs, cur_file))
                        if dbg_cmds_combined:
                            try:
                                vm.debug_feed_commands(dbg_cmds_combined)
                            except Exception:
                                pass
                    vm.run(chunk)
                except Exception as e:
                    # Optional debug: print full traceback when EL_DEBUG_TRACE is set
                    try:
                        if os.getenv('EL_DEBUG_TRACE'):
                            import traceback as _tb  # local import to avoid overhead normally
                            _tb.print_exc()
                    except Exception:
                        pass
                    print(f"Error: {e}", file=sys.stderr)
                    sys.exit(1)
    except (LexError, ParseError, RuntimeErrorEL) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        # Any other uncaught exception (e.g. a raw Python ZeroDivisionError
        # or UserExceptionEL from EL code with no matching except clause)
        # should still exit cleanly instead of dumping a raw Python
        # traceback, matching the VM engine's error handling above.
        if os.getenv('EL_DEBUG_TRACE'):
            import traceback as _tb
            _tb.print_exc()
        if isinstance(e, UserExceptionEL):
            exc_val = e.value
            if isinstance(exc_val, dict):
                exc_type = exc_val.get('__type__')
                type_name = getattr(exc_type, 'name', 'Exception')
                msg = exc_val.get('value', '')
                print(f"Error: {type_name}: {msg}", file=sys.stderr)
            else:
                print(f"Error: {exc_val}", file=sys.stderr)
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def _parse_breakpoints(specs: list[str], default_file: str) -> list[tuple[str, int, str | None]]:
    """Parse breakpoint specs.

    Supported forms:
    - file:line
    - :line (uses default_file)
    - file:line?COND (conditional breakpoint)
    - :line?COND (conditional breakpoint on default_file)
    Multiple specs can be provided and may be separated by commas/semicolons at the CLI level.
    """
    out: list[tuple[str, int, str | None]] = []
    for s in specs:
        s = s.strip()
        if not s:
            continue
        cond_str: str | None = None
        # Extract condition suffix if present
        if '?' in s:
            s, cond_str = s.split('?', 1)
            cond_str = cond_str.strip()
            if cond_str == "":
                cond_str = None
        if ':' in s:
            f, ln = s.rsplit(':', 1)
            f = f.strip()
            try:
                line = int(ln.strip())
            except Exception:
                continue
            if not f:
                f = default_file
            out.append((str(Path(f).resolve()), line, cond_str))
        else:
            # Only a line provided -> use default file
            try:
                line = int(s)
            except Exception:
                continue
            out.append((str(Path(default_file).resolve()), line, cond_str))
    return out
