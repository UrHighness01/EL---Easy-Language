from __future__ import annotations

import argparse
import sys
from pathlib import Path
import glob
try:
    from importlib.metadata import version as _pkg_version, PackageNotFoundError  # Python 3.8+
except Exception:  # pragma: no cover
    _pkg_version = None  # type: ignore
    PackageNotFoundError = Exception  # type: ignore

from .lexer import Lexer, LexError
from .parser import Parser, ParseError
from .interpreter import Interpreter, RuntimeErrorEL
from .formatter import format_source
from .linter import lint_source, lint_ast, preprocess_source, compute_suppressions
from .fixer import apply_fixes
from .optimizer import optimize_block
import os
from typing import Any, Dict
import concurrent.futures as _fut
try:
    import tomllib  # Python 3.11+
except Exception:  # pragma: no cover
    tomllib = None  # type: ignore
import fnmatch


def _get_version() -> str:
    # Try to read package version to keep CLI in sync with pyproject
    try:
        if _pkg_version is not None:
            return _pkg_version("el-lang")
    except PackageNotFoundError:
        pass
    except Exception:
        pass
    # Fallback for source tree execution without installation
    return "0.2.0.dev0"

VERSION = _get_version()


def run_source(src: str, filename: str | None = None, extra_paths: list[str] | None = None):
    lexer = Lexer(src)
    tokens = lexer.lex()
    parser = Parser(tokens)
    program = parser.parse()
    interp = Interpreter()
    # Allow EL_PATH to extend module search path (os-pathsep separated)
    el_path = os.getenv('EL_PATH')
    if el_path:
        interp.module_search_path.extend([p for p in el_path.split(os.pathsep) if p])
    if extra_paths:
        for p in extra_paths:
            if p and p not in interp.module_search_path:
                interp.module_search_path.append(p)
    if filename:
        interp.current_file_name = filename
    interp.exec(program)


def run_file(path: Path, extra_paths: list[str] | None = None):
    try:
        src = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"File not found: {path}", file=sys.stderr)
        sys.exit(1)
    try:
        run_source(src, filename=str(path), extra_paths=extra_paths)
    except (LexError, ParseError, RuntimeErrorEL) as e:
        # Print errors with context when possible
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


def repl():
    print(f"EL {VERSION} — Easy Language REPL. Blank line to execute. Ctrl+C to exit.")
    interp = Interpreter()
    buf: list[str] = []
    while True:
        try:
            prompt = "... " if buf else "el> "
            line = input(prompt)
        except KeyboardInterrupt:
            print()
            break
        except EOFError:
            print()
            break
        if line.strip() == "":
            if not buf:
                continue
            src = "\n".join(buf)
            buf.clear()
            try:
                tokens = Lexer(src).lex()
                program = Parser(tokens).parse()
                interp.exec(program)
            except (LexError, ParseError, RuntimeErrorEL) as e:
                print(f"Error: {e}")
            continue
        buf.append(line)


def main(argv: list[str] | None = None):
    provided_args = argv if argv is not None else sys.argv[1:]
    # Use RawTextHelpFormatter so our epilog/tips render with line breaks
    parser = argparse.ArgumentParser(
        prog="el",
        description="EL (Easy Language) interpreter",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "Tips:\n"
            "  - Use 'el lint --fix' to apply conservative auto-fixes; '\n"
            "    add '--fix-diff' to preview a unified diff without writing.\n"
            "  - Use --fix-rules=@empty-branches to remove empty else/elif/except/try-else/finally blocks.\n"
            "  - Other macros: @redundant-parens (L3026–L3031), @style-basics (L3020,L3023,L3025,L3032), @all-parens-and-branches, @safe-default-fixes.\n"
            "  - Read/write from stdin/stdout using '--stdin' or '-' as a path.\n"
            "  - Inspect suppressions with '--explain-suppressions' (text or --format=json).\n"
            "  - Extend module search paths with '-I <dir>' or the EL_PATH env var.\n"
            "  - See docs: docs/README.md (Auto-fixes and Imports & search paths)."
        ),
    )
    parser.add_argument("command", nargs="?", choices=["run", "fmt", "lint", "cache"], help="Command to run. Empty for REPL.")
    parser.add_argument("file", nargs="?", help="Source file to run")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--config", help="Path to el.toml configuration file to use (default: ./el.toml)")
    parser.add_argument("-I", "--path", action="append", help="Add a directory to the module search path (can be used multiple times)")
    parser.add_argument("--opt", action="store_true", help="Enable basic AST optimizations (constant folding)")
    parser.add_argument("--ir-opt", action="store_true", help="Enable simple IR peephole optimization in VM mode")
    # fmt options (only used when command == fmt)
    parser.add_argument("--write", action="store_true", help="Write the formatted result back to the file(s)")
    parser.add_argument("--check", action="store_true", help="Exit non-zero if files would be reformatted")
    parser.add_argument("--diff", action="store_true", help="Show unified diff for changes instead of printing formatted content (no effect with --write or stdin mode)")
    parser.add_argument("--stdin", action="store_true", help="Read from stdin and write to stdout (same as passing '-' as path)")
    parser.add_argument("paths", nargs="*", help="Files to format or lint (for 'fmt'/'lint') or targets for 'cache' subcommands")
    parser.add_argument("--fix", action="store_true", help="Apply conservative auto-fixes before linting")
    parser.add_argument("--fix-diff", action="store_true", help="Show unified diff for auto-fixes instead of writing changes")
    parser.add_argument("--dry-run", action="store_true", help="Alias for --fix-diff (preview auto-fixes without writing)")
    parser.add_argument("--fix-rules", help="Comma-separated rule codes to fix (e.g., L3020,L3021). Defaults to all safe fixes.")
    parser.add_argument("--fail-on", choices=["error", "warning"], default="error", help="Exit code threshold for 'lint'")
    parser.add_argument("--format", choices=["text", "json"], default="text", help="Output format for 'lint' (and report mode for 'fmt')")
    parser.add_argument("--json-summary", action="store_true", help="When using --format=json, wrap diagnostics with a summary block")
    parser.add_argument("--json-summary-only", action="store_true", help="When using --format=json, output only a summary object (no diagnostics)")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-diagnostic output in text mode for 'lint' (exit code still reflects status)")
    parser.add_argument("--summary", action="store_true", help="In text mode, print a one-line summary after diagnostics")
    parser.add_argument("--summary-only", action="store_true", help="In text mode, print only a one-line summary (implies --quiet)")
    parser.add_argument("--list-rules", action="store_true", help="List linter rule codes and exit")
    parser.add_argument("--explain", help="Explain a linter rule code and exit (e.g., L1001)")
    parser.add_argument("--list-fix-macros", action="store_true", help="List available fix macros (for --fix-rules) and exit")
    parser.add_argument("--explain-macro", help="Explain a fix macro and exit (e.g., @empty-branches)")
    parser.add_argument("--explain-suppressions", action="store_true", help="Show suppression directives found in files (inline, disable-next, file-disable)")
    parser.add_argument("--effective-mode", choices=["code", "physical"], help="When using --explain-suppressions, choose how to compute disable-next-effective mapping (default: follows el.toml [lint].disable_next_mode or 'code')")
    parser.add_argument("--color", choices=["auto", "always", "never"], default="auto", help="Colorize lint output in text mode: auto|always|never")
    parser.add_argument("--jobs", type=int, help="Number of parallel workers for 'lint' (overrides [lint].jobs; ignored when fixing)")
    parser.add_argument("--engine", choices=["interp", "vm"], default="interp", help="Execution engine for 'run': interp|vm (experimental)")
    parser.add_argument("--disasm", action="store_true", help="When using --engine vm, print IR disassembly before execution")
    parser.add_argument("--disasm-consts", action="store_true", help="When using --engine vm with --disasm, include constants table")
    parser.add_argument("--disasm-color", action="store_true", help="When using --engine vm with --disasm, colorize output (ANSI)")
    parser.add_argument("--disasm-no-color", action="store_true", help="When using --engine vm with --disasm, force-disable color even if --disasm-color is provided")
    parser.add_argument("--disasm-legend", action="store_true", help="When using --engine vm with --disasm, append a legend of jump labels")
    parser.add_argument("--disasm-loc", dest="disasm_loc", choices=["show","hide"], help="When using --engine vm with --disasm, show or hide source locations (@line:col) in output")
    parser.add_argument("--disasm-repr-limit", type=int, help="When using --engine vm with --disasm, truncate long constant reprs to N chars (omit to disable)")
    parser.add_argument("--disasm-columns", action="store_true", help="When using --engine vm with --disasm, align opcode/arg columns")
    parser.add_argument("--disasm-blocks", action="store_true", help="When using --engine vm with --disasm, group instructions into labeled blocks")
    parser.add_argument("--disasm-style", choices=["compact", "columns", "blocks", "columns+legend", "blocks+columns"], help="Preset disassembly formatting: compact, columns, blocks, columns+legend, or blocks+columns")
    parser.add_argument("--disasm-no-columns", action="store_true", help="Disable column-aligned disassembly even if enabled in config")
    parser.add_argument("--disasm-no-blocks", action="store_true", help="Disable blocks view disassembly even if enabled in config")
    parser.add_argument("--disasm-out", help="When using --engine vm with --disasm, write disassembly to this file instead of stdout")
    parser.add_argument("--trace", action="store_true", help="When using --engine vm, print a simple execution trace")
    parser.add_argument("--trace-verbose", action="store_true", help="When using --engine vm, include stack snapshot in the trace")
    parser.add_argument("--trace-locals", action="store_true", help="When using --engine vm with --trace-verbose, include locals snapshot")
    parser.add_argument("--trace-upvalues", action="store_true", help="When using --engine vm with --trace-verbose, include upvalues snapshot (if available)")
    parser.add_argument("--trace-upvalues-names", action="store_true", help="When using --engine vm with --trace-upvalues, include upvalue names (name=value)")
    parser.add_argument("--trace-repr-limit", type=int, help="When using --engine vm with --trace-verbose, truncate long reprs to N chars in snapshots")
    parser.add_argument("--trace-every", type=int, help="When using --engine vm with --trace, print only every Nth instruction")
    parser.add_argument("--trace-every-ms", type=int, help="When using --engine vm with --trace, emit at most one record per N milliseconds (time-based sampling)")
    parser.add_argument("--trace-labels", action="store_true", help="When using --engine vm with --trace, include label name when ip is a jump target")
    parser.add_argument("--trace-src", action="store_true", help="When using --engine vm with --trace, include source location if available")
    parser.add_argument("--trace-json", action="store_true", help="When using --engine vm with --trace, emit one JSON object per instruction")
    parser.add_argument("--trace-json-lite", action="store_true", help="When using --engine vm with --trace-json, omit heavy fields for smaller records (stack/locals/upvalues)")
    parser.add_argument("--trace-out", help="When using --engine vm with --trace, write trace output to this file instead of stdout")
    parser.add_argument("--trace-gzip", action="store_true", help="When using --engine vm with --trace, gzip-compress the trace output file (ignored for stdout)")
    parser.add_argument("--trace-max-bytes", type=int, help="When using --engine vm with --trace, rotate the trace file after it reaches this many bytes (size-based rotation)")
    parser.add_argument("--trace-rotate-keep", type=int, help="When using --engine vm with --trace-max-bytes, keep up to N rotated files (default: 5)")
    parser.add_argument("--trace-rotate-interval", help="When using --engine vm with --trace, rotate the trace file periodically: one of sec|min|hour|day (aliases supported). Experimental.")
    parser.add_argument("--trace-filter", help="When using --engine vm with --trace, filter records. Example: 'op=ADD,JUMP ip>=10 ip<=100'")
    parser.add_argument("--trace-tag", help="When using --engine vm with --trace, attach a user-provided tag to each JSON record (field 'tag')")
    parser.add_argument("--trace-json-filter", help="When using --engine vm with --trace-json, filter by JSON fields (e.g., 'stack_size>=5 op=ADD fn~/^Foo/'). Use /regex/flags with optional i for case-insensitive.")
    parser.add_argument("--no-trace", action="store_true", help="Disable tracing even if enabled by config")
    parser.add_argument("--profile-vm", action="store_true", help="When using --engine vm, print a simple opcode execution profile at exit")
    parser.add_argument("--no-profile-vm", action="store_true", help="Disable VM profiling even if enabled by config")
    parser.add_argument("--profile-vm-json", action="store_true", help="When using --engine vm with --profile-vm, emit JSON instead of text")
    parser.add_argument("--profile-vm-top", type=int, help="When using --engine vm with --profile-vm, show only top N opcodes")
    parser.add_argument("--profile-vm-out", help="When using --engine vm with --profile-vm, write output to this file instead of stdout")
    parser.add_argument("--profile-vm-categories", action="store_true", help="When using --engine vm with --profile-vm, include a grouped category summary")
    parser.add_argument("--profile-vm-export", choices=["speedscope", "chrome", "collapsed", "csv"], help="When using --engine vm with --profile-vm, export profile to a format (e.g. speedscope, chrome, collapsed, csv)")
    parser.add_argument("--profile-vm-export-out", help="When using --engine vm with --profile-vm-export, write the exported profile to this file")
    parser.add_argument("--profile-vm-min-pct", type=float, help="When using --engine vm with --profile-vm, hide ops below this percent of total (e.g., 1.0)")
    parser.add_argument("--profile-vm-min-count", type=int, help="When using --engine vm with --profile-vm, hide ops with counts below this minimum")
    parser.add_argument("--profile-vm-sort", choices=["name","count"], help="When using --engine vm with --profile-vm, sort by name or count (default: count)")
    parser.add_argument("--profile-vm-order", choices=["asc","desc"], help="When using --engine vm with --profile-vm, sort order asc or desc (default: desc for count, asc for name)")
    parser.add_argument("--profile-vm-quiet-summary", action="store_true", help="When exporting, suppress the human-readable summary in stdout (export still prints or writes)")

    # Caching toggles
    _cache_group = parser.add_mutually_exclusive_group()
    _cache_group.add_argument("--no-ast-cache", action="store_true", help="Disable on-disk AST import cache for this run (interp engine)")
    _cache_group.add_argument("--ast-cache", action="store_true", help="Enable on-disk AST import cache for this run (interp engine)")
    # VM bytecode cache toggles
    _vm_cache_group = parser.add_mutually_exclusive_group()
    _vm_cache_group.add_argument("--no-bc-cache", action="store_true", help="Disable on-disk bytecode cache for this run (vm engine)")
    _vm_cache_group.add_argument("--bc-cache", action="store_true", help="Enable on-disk bytecode cache for this run (vm engine)")

    ns = parser.parse_args(argv)
    # --dry-run is an alias for --fix-diff
    if getattr(ns, 'dry_run', False):
        ns.fix_diff = True
    # Load el.toml configuration (optional; after parsing to support --config)
    cfg: Dict[str, Any] = {}
    cfg_path = Path(ns.config) if getattr(ns, 'config', None) else Path("el.toml")
    if cfg_path.exists() and tomllib is not None:
        try:
            with cfg_path.open('rb') as f:
                cfg = tomllib.load(f)
        except Exception:
            cfg = {}
    # Compat shim: the global positional 'file' is intended for 'run' but argparse
    # captures it for other commands too. If command is 'fmt' or 'lint' and no
    # paths were provided but 'file' was, treat 'file' as a single path.
    if ns.command in ("fmt", "lint"):
        if (not ns.paths) and getattr(ns, 'file', None):
            ns.paths = [ns.file]
    if ns.command == "run":
        if not ns.file:
            print("Usage: el run <file>", file=sys.stderr)
            sys.exit(2)
        # Read file to optionally optimize
        path = Path(ns.file)
        try:
            src = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"File not found: {path}", file=sys.stderr)
            sys.exit(1)
        # Parse
        from .lexer import Lexer
        from .parser import Parser
        try:
            tokens = Lexer(src).lex()
            program = Parser(tokens).parse()
            # Allow config default for run.opt when flag not provided
            if not ns.opt and cfg.get('run', {}).get('opt', False) and ('--opt' not in provided_args):
                ns.opt = True
            if ns.opt:
                lims = cfg.get('opt', {}) if isinstance(cfg.get('opt', {}), dict) else {}
                try:
                    program = optimize_block(program, **lims)
                except TypeError:
                    program = optimize_block(program)
            if ns.engine == "interp":
                interp = Interpreter()
                # Configure AST cache toggle from env/config
                # Env takes precedence to disable; config can enable/disable by default
                try:
                    cache_cfg = cfg.get('cache', {}) if isinstance(cfg.get('cache', {}), dict) else {}
                except Exception:
                    cache_cfg = {}
                # Default is enabled unless config explicitly disables
                if 'enable' in cache_cfg:
                    interp.enable_ast_cache = bool(cache_cfg.get('enable'))
                if 'disable' in cache_cfg:
                    # allow either key; 'disable' wins if set true
                    if bool(cache_cfg.get('disable')):
                        interp.enable_ast_cache = False
                _disable_env = (os.getenv('EL_DISABLE_AST_CACHE') or '').strip().lower()
                _env_disabled = _disable_env in ('1', 'true', 'yes', 'on')
                if _env_disabled:
                    interp.enable_ast_cache = False
                # CLI flags override config, but cannot re-enable if env disabled
                if not _env_disabled:
                    if getattr(ns, 'no_ast_cache', False):
                        interp.enable_ast_cache = False
                    elif getattr(ns, 'ast_cache', False):
                        interp.enable_ast_cache = True
                # Allow EL_PATH to extend module search path (os-pathsep separated)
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
                # Experimental VM: compile a small subset (literals, + - * /, vars, assigns, if/else, return)
                from .compiler import compile_to_chunk
                from .vm import VM
                from .disasm import disassemble, disassemble_with_constants, disassemble_colored, disassemble_with_constants_colored, SHOW_LEGEND as _SHOW_LEGEND, REPR_LIMIT as _REPR_LIMIT, SHOW_LOC as _SHOW_LOC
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
                # CLI overrides when env did not disable
                if not _bc_env_disabled:
                    if getattr(ns, 'no_bc_cache', False):
                        use_bc_cache = False
                    elif getattr(ns, 'bc_cache', False):
                        use_bc_cache = True
                # If we are only disassembling, we still benefit from cache since we need the chunk
                # Try load from cache, else compile and optionally write
                chunk = None
                if use_bc_cache:
                    try:
                        from .cli import VERSION as _EL_VER
                    except Exception:
                        _EL_VER = "0"
                    try:
                        from .cache import load_chunk_from_cache, write_chunk_cache
                    except Exception:
                        load_chunk_from_cache = None  # type: ignore
                        write_chunk_cache = None  # type: ignore
                    if load_chunk_from_cache is not None:
                        chunk = load_chunk_from_cache(path, _EL_VER)
                if chunk is None:
                    chunk = compile_to_chunk(program)
                    # IR optimizer toggle via flag or config [opt.ir] boolean happens after potential cache load as well
                    if use_bc_cache and 'write_chunk_cache' in locals() and write_chunk_cache is not None:
                        try:
                            from .cli import VERSION as _EL_VER2
                        except Exception:
                            _EL_VER2 = "0"
                        try:
                            write_chunk_cache(path, _EL_VER2, chunk)
                        except Exception:
                            pass
                # IR optimizer toggle via flag or config [opt.ir] boolean
                ir_cfg = cfg.get('opt', {}).get('ir', None)
                if (ns.ir_opt or (isinstance(ir_cfg, bool) and ir_cfg)) and not ns.disasm:
                    peephole(chunk)
                if ns.disasm:
                    # Optional disassembler tweaks from config
                    try:
                        from . import disasm as _dis
                        # Start from config defaults
                        _dis.SHOW_LEGEND = bool(cfg.get('disasm', {}).get('legend', False))
                        rl = cfg.get('disasm', {}).get('repr_limit', None)
                        _dis.REPR_LIMIT = (int(rl) if rl is not None else None)
                        # Control showing source locations in disassembly
                        loc_cfg = cfg.get('disasm', {}).get('loc', None)
                        if isinstance(loc_cfg, bool):
                            _dis.SHOW_LOC = bool(loc_cfg)
                        elif isinstance(loc_cfg, str):
                            if loc_cfg.lower() in ('show', 'true', 'yes', 'on'):
                                _dis.SHOW_LOC = True
                            elif loc_cfg.lower() in ('hide', 'false', 'no', 'off'):
                                _dis.SHOW_LOC = False
                        # Apply style preset from config first (if any)
                        try:
                            style_cfg = cfg.get('disasm', {}).get('style')
                            if isinstance(style_cfg, str) and style_cfg:
                                _dis.set_style(style_cfg)
                        except Exception:
                            pass
                        # Formatting controls (columns/blocks) via config, then CLI overrides
                        try:
                            cols = cfg.get('disasm', {}).get('columns')
                            if isinstance(cols, bool):
                                _dis.COLUMNS_MODE = cols
                            blocks = cfg.get('disasm', {}).get('blocks')
                            if isinstance(blocks, bool):
                                _dis.BLOCKS_VIEW = blocks
                        except Exception:
                            pass
                        # CLI overrides when provided
                        if getattr(ns, 'disasm_legend', False):
                            _dis.SHOW_LEGEND = True
                        if getattr(ns, 'disasm_repr_limit', None) is not None:
                            try:
                                _dis.REPR_LIMIT = int(ns.disasm_repr_limit)
                            except Exception:
                                _dis.REPR_LIMIT = None
                        if getattr(ns, 'disasm_loc', None) is not None:
                            _dis.SHOW_LOC = (ns.disasm_loc == 'show')
                        # Style preset first, then fine-grained toggles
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
                    # TTY-aware color default with optional config override
                    has_color_flag = ('--disasm-color' in provided_args) or ('--disasm-no-color' in provided_args)
                    if has_color_flag:
                        use_color = bool(getattr(ns, 'disasm_color', False)) and (not getattr(ns, 'disasm_no_color', False))
                    else:
                        # Check el.toml [disasm].color = auto|always|never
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
                    # Support writing disassembly to a file via CLI or config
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
                            # Fallback to stdout if writing fails
                            print(out_text)
                    else:
                        print(out_text)
                # Configure default tracing options from el.toml unless overridden by CLI
                try:
                    tr_cfg = cfg.get('trace', {}) if isinstance(cfg.get('trace', {}), dict) else {}
                except Exception:
                    tr_cfg = {}
                # Helper to check if a flag was explicitly provided on CLI
                def _cli_has(flag: str) -> bool:
                    return flag in provided_args
                # Enable trace by default when configured, unless user explicitly disabled it (no explicit-off notion),
                # so we only turn it on if user didn't pass --trace and config says enable=true
                if (not _cli_has('--trace')) and (not getattr(ns, 'no_trace', False)) and bool(tr_cfg.get('enable', False)):
                    ns.trace = True
                # Apply sub-option defaults only if not specified on CLI
                if ns.trace:
                    if (not _cli_has('--trace-verbose')) and (not getattr(ns, 'trace_verbose', False)):
                        ns.trace_verbose = bool(tr_cfg.get('verbose', False))
                    if (not _cli_has('--trace-locals')) and (not getattr(ns, 'trace_locals', False)):
                        ns.trace_locals = bool(tr_cfg.get('locals', False))
                    if (not _cli_has('--trace-upvalues')) and (not getattr(ns, 'trace_upvalues', False)):
                        ns.trace_upvalues = bool(tr_cfg.get('upvalues', False))
                    if (not _cli_has('--trace-upvalues-names')) and (not getattr(ns, 'trace_upvalues_names', False)):
                        ns.trace_upvalues_names = bool(tr_cfg.get('upvalues_names', False))
                    if (not _cli_has('--trace-repr-limit')) and (getattr(ns, 'trace_repr_limit', None) is None):
                        rl = tr_cfg.get('repr_limit', None)
                        try:
                            ns.trace_repr_limit = int(rl) if rl is not None else None
                        except Exception:
                            ns.trace_repr_limit = None
                    if (not _cli_has('--trace-every')) and (getattr(ns, 'trace_every', None) is None):
                        ev = tr_cfg.get('every', None)
                        try:
                            ns.trace_every = int(ev) if ev is not None else None
                        except Exception:
                            ns.trace_every = None
                    if (not _cli_has('--trace-every-ms')) and (getattr(ns, 'trace_every_ms', None) is None):
                        evms = tr_cfg.get('every_ms', None)
                        try:
                            ns.trace_every_ms = int(evms) if evms is not None else None
                        except Exception:
                            ns.trace_every_ms = None
                    if (not _cli_has('--trace-labels')) and (not getattr(ns, 'trace_labels', False)):
                        ns.trace_labels = bool(tr_cfg.get('labels', False))
                    if (not _cli_has('--trace-src')) and (not getattr(ns, 'trace_src', False)):
                        ns.trace_src = bool(tr_cfg.get('src', False))
                    if (not _cli_has('--trace-json')) and (not getattr(ns, 'trace_json', False)):
                        ns.trace_json = bool(tr_cfg.get('json', False))
                    # default json_lite from config
                    if (not _cli_has('--trace-json-lite')) and (not getattr(ns, 'trace_json_lite', False)):
                        ns.trace_json_lite = bool(tr_cfg.get('json_lite', False))
                    if (not _cli_has('--trace-out')) and (getattr(ns, 'trace_out', None) is None):
                        to = tr_cfg.get('out', None)
                        ns.trace_out = str(to) if isinstance(to, str) and to else None
                    if (not _cli_has('--trace-gzip')) and (not getattr(ns, 'trace_gzip', False)):
                        ns.trace_gzip = bool(tr_cfg.get('gzip', False))
                    if (not _cli_has('--trace-max-bytes')) and (getattr(ns, 'trace_max_bytes', None) is None):
                        tmb = tr_cfg.get('max_bytes', None)
                        try:
                            ns.trace_max_bytes = int(tmb) if tmb is not None else None
                        except Exception:
                            ns.trace_max_bytes = None
                    if (not _cli_has('--trace-rotate-keep')) and (getattr(ns, 'trace_rotate_keep', None) is None):
                        trk = tr_cfg.get('rotate_keep', None)
                        try:
                            ns.trace_rotate_keep = int(trk) if trk is not None else None
                        except Exception:
                            ns.trace_rotate_keep = None
                    if (not _cli_has('--trace-rotate-interval')) and (getattr(ns, 'trace_rotate_interval', None) is None):
                        tri = tr_cfg.get('rotate_interval', None)
                        ns.trace_rotate_interval = str(tri) if isinstance(tri, (str, int, float)) else None
                    if (not _cli_has('--trace-filter')) and (getattr(ns, 'trace_filter', None) is None):
                        tf = tr_cfg.get('filter', None)
                        ns.trace_filter = str(tf) if isinstance(tf, str) and tf else None
                    if (not _cli_has('--trace-tag')) and (getattr(ns, 'trace_tag', None) is None):
                        tg = tr_cfg.get('tag', None)
                        ns.trace_tag = str(tg) if isinstance(tg, str) and tg else None
                    if (not _cli_has('--trace-json-filter')) and (getattr(ns, 'trace_json_filter', None) is None):
                        tjf = tr_cfg.get('json_filter', None)
                        ns.trace_json_filter = str(tjf) if isinstance(tjf, str) and tjf else None
                # Configure default profiling options from el.toml unless overridden by CLI
                try:
                    prof_cfg = cfg.get('profile', {}) if isinstance(cfg.get('profile', {}), dict) else {}
                except Exception:
                    prof_cfg = {}
                # Helper to tell if a flag was given on CLI with or without a value
                def _cli_has_val(flag: str) -> bool:
                    return any(a == flag or a.startswith(flag + '=') for a in provided_args)
                # Enable profiling by default when configured and not explicitly requested via CLI
                if (not _cli_has_val('--profile-vm')) and (not getattr(ns, 'no_profile_vm', False)) and bool(prof_cfg.get('enable', False)):
                    ns.profile_vm = True
                if getattr(ns, 'profile_vm', False):
                    if (not _cli_has_val('--profile-vm-json')) and (not getattr(ns, 'profile_vm_json', False)):
                        ns.profile_vm_json = bool(prof_cfg.get('json', False))
                    if (not _cli_has_val('--profile-vm-top')) and (getattr(ns, 'profile_vm_top', None) is None):
                        tv = prof_cfg.get('top', None)
                        try:
                            ns.profile_vm_top = int(tv) if tv is not None else None
                        except Exception:
                            ns.profile_vm_top = None
                    if (not _cli_has_val('--profile-vm-out')) and (getattr(ns, 'profile_vm_out', None) is None):
                        pout = prof_cfg.get('out', None)
                        ns.profile_vm_out = str(pout) if isinstance(pout, str) and pout else None
                    if (not _cli_has_val('--profile-vm-categories')) and (not getattr(ns, 'profile_vm_categories', False)):
                        ns.profile_vm_categories = bool(prof_cfg.get('categories', False))
                    if (not _cli_has_val('--profile-vm-export')) and (getattr(ns, 'profile_vm_export', None) is None):
                        pexp = prof_cfg.get('export', None)
                        ns.profile_vm_export = str(pexp) if isinstance(pexp, str) and pexp else None
                    if (not _cli_has_val('--profile-vm-export-out')) and (getattr(ns, 'profile_vm_export_out', None) is None):
                        pexout = prof_cfg.get('export_out', None)
                        ns.profile_vm_export_out = str(pexout) if isinstance(pexout, str) and pexout else None
                    if (not _cli_has_val('--profile-vm-min-pct')) and (getattr(ns, 'profile_vm_min_pct', None) is None):
                        mp = prof_cfg.get('min_pct', None)
                        try:
                            ns.profile_vm_min_pct = float(mp) if mp is not None else None
                        except Exception:
                            ns.profile_vm_min_pct = None
                    if (not _cli_has_val('--profile-vm-min-count')) and (getattr(ns, 'profile_vm_min_count', None) is None):
                        mc = prof_cfg.get('min_count', None)
                        try:
                            ns.profile_vm_min_count = int(mc) if mc is not None else None
                        except Exception:
                            ns.profile_vm_min_count = None
                    if (not _cli_has_val('--profile-vm-quiet-summary')) and (not getattr(ns, 'profile_vm_quiet_summary', False)):
                        ns.profile_vm_quiet_summary = bool(prof_cfg.get('quiet_summary', False))
                    if (not _cli_has_val('--profile-vm-sort')) and (getattr(ns, 'profile_vm_sort', None) is None):
                        ps = prof_cfg.get('sort', None)
                        ns.profile_vm_sort = str(ps) if isinstance(ps, str) and ps else None
                    if (not _cli_has_val('--profile-vm-order')) and (getattr(ns, 'profile_vm_order', None) is None):
                        po = prof_cfg.get('order', None)
                        ns.profile_vm_order = str(po) if isinstance(po, str) and po else None

                VM(
                    trace=bool(ns.trace),
                    trace_verbose=bool(getattr(ns, 'trace_verbose', False)),
                    trace_locals=bool(getattr(ns, 'trace_locals', False)),
                    trace_upvalues=bool(getattr(ns, 'trace_upvalues', False)),
                    trace_upvalues_names=bool(getattr(ns, 'trace_upvalues_names', False)),
                    trace_repr_limit=int(getattr(ns, 'trace_repr_limit', 0)) if getattr(ns, 'trace_repr_limit', None) is not None else None,
                    trace_every=int(getattr(ns, 'trace_every', 0)) if getattr(ns, 'trace_every', None) is not None else None,
                    trace_every_ms=int(getattr(ns, 'trace_every_ms', 0)) if getattr(ns, 'trace_every_ms', None) is not None else None,
                    trace_labels=bool(getattr(ns, 'trace_labels', False)),
                    trace_src=bool(getattr(ns, 'trace_src', False)),
                    trace_json=bool(getattr(ns, 'trace_json', False)),
                    trace_json_lite=bool(getattr(ns, 'trace_json_lite', False)),
                    trace_out=getattr(ns, 'trace_out', None),
                    trace_gzip=bool(getattr(ns, 'trace_gzip', False)),
                    trace_max_bytes=(int(getattr(ns, 'trace_max_bytes', 0)) if getattr(ns, 'trace_max_bytes', None) is not None else None),
                    trace_rotate_keep=(int(getattr(ns, 'trace_rotate_keep', 0)) if getattr(ns, 'trace_rotate_keep', None) is not None else None),
                    trace_rotate_interval=getattr(ns, 'trace_rotate_interval', None),
                    trace_filter=getattr(ns, 'trace_filter', None),
                    trace_tag=getattr(ns, 'trace_tag', None),
                    trace_json_filter=getattr(ns, 'trace_json_filter', None),
                    profile=bool(getattr(ns, 'profile_vm', False)),
                    profile_json=bool(getattr(ns, 'profile_vm_json', False)),
                    profile_topn=int(getattr(ns, 'profile_vm_top', 0)) if getattr(ns, 'profile_vm_top', None) is not None else None,
                    profile_out=getattr(ns, 'profile_vm_out', None),
                    profile_categories=bool(getattr(ns, 'profile_vm_categories', False)),
                    profile_export=getattr(ns, 'profile_vm_export', None),
                    profile_export_out=getattr(ns, 'profile_vm_export_out', None),
                    profile_min_pct=(float(getattr(ns, 'profile_vm_min_pct', 0.0)) if getattr(ns, 'profile_vm_min_pct', None) is not None else None),
                    profile_min_count=(int(getattr(ns, 'profile_vm_min_count', 0)) if getattr(ns, 'profile_vm_min_count', None) is not None else None),
                    profile_sort=getattr(ns, 'profile_vm_sort', None),
                    profile_order=getattr(ns, 'profile_vm_order', None),
                    profile_quiet_summary=bool(getattr(ns, 'profile_vm_quiet_summary', False)),
                ).run(chunk)
        except (LexError, ParseError, RuntimeErrorEL) as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    elif ns.command == "fmt":
        if not ns.paths:
            print("Usage: el fmt [--write|--check] <files...>", file=sys.stderr)
            sys.exit(2)
    # Load ignore patterns from .elfmtignore in CWD (optional)
        fmt_ignore: list[str] = []
        ig = Path(".elfmtignore")
        if ig.exists():
            try:
                for line in ig.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if not s or s.startswith('#'):
                        continue
                    fmt_ignore.append(s)
            except Exception:
                pass
        # Merge ignore from el.toml [fmt.ignore]
        for pat in cfg.get('fmt', {}).get('ignore', []) or []:
            if isinstance(pat, str):
                fmt_ignore.append(pat)
        # Special case '--stdin' or '-' to read from stdin
        if ns.stdin or (len(ns.paths) == 1 and ns.paths[0] == '-'):
            original = sys.stdin.read()
            fmt_tabw = int(cfg.get('fmt', {}).get('tab_width', 4) or 4)
            fmt_final = bool(cfg.get('fmt', {}).get('ensure_final_newline', True))
            fmt_trail = cfg.get('fmt', {}).get('max_trailing_blank_lines', None)
            if isinstance(fmt_trail, bool):
                fmt_trail = int(bool(fmt_trail))
            elif isinstance(fmt_trail, (int, float)):
                try:
                    fmt_trail = max(0, int(fmt_trail))
                except Exception:
                    fmt_trail = None
            else:
                fmt_trail = None
            formatted = format_source(original, tab_width=fmt_tabw, ensure_final_newline=fmt_final, max_trailing_blank_lines=fmt_trail)
            if ns.format == 'json':
                import json
                changed = (formatted != original)
                if ns.diff:
                    import difflib
                    diff = difflib.unified_diff(
                        original.splitlines(keepends=True),
                        formatted.splitlines(keepends=True),
                        fromfile='<stdin>',
                        tofile='<stdin> (formatted)'
                    )
                    out_obj = {"file": "<stdin>", "changed": changed, "written": False, "diff": ''.join(diff)}
                else:
                    out_obj = {"file": "<stdin>", "changed": changed, "written": False, "output": formatted}
                print(json.dumps(out_obj, ensure_ascii=False))
                # --check semantics: exit nonzero if changes would be made
                if ns.check and changed:
                    sys.exit(1)
                return
            else:
                # In stdin/stdout text mode, ignore --write/--check and always print to stdout
                print(formatted, end="")
                return
        # Expand globs and directories
        file_set: set[Path] = set()
        for pattern in ns.paths:
            # Directory => recursive .el search
            p = Path(pattern)
            if p.is_dir():
                for f in p.rglob("*.el"):
                    if f.is_file():
                        file_set.add(f)
                continue
            # Glob patterns (including **)
            matched = [Path(x) for x in glob.glob(pattern, recursive=True)]
            if matched:
                for f in matched:
                    if f.is_file():
                        file_set.add(f)
                continue
            # Fallback: treat as a single file path
            file_set.add(p)

        # Apply ignore patterns
        if fmt_ignore:
            def _is_ignored(path: Path) -> bool:
                p = path.as_posix()
                return any(fnmatch.fnmatch(p, pat) for pat in fmt_ignore)
            file_set = {f for f in file_set if not _is_ignored(f)}

        # Formatter options via el.toml: [fmt] tab_width, ensure_final_newline
        did_change = False
        results_for_json = [] if ns.format == 'json' else []
        fmt_tabw = int(cfg.get('fmt', {}).get('tab_width', 4) or 4)
        fmt_final = bool(cfg.get('fmt', {}).get('ensure_final_newline', True))
        fmt_trail = cfg.get('fmt', {}).get('max_trailing_blank_lines', None)
        if isinstance(fmt_trail, bool):  # allow falsey
            fmt_trail = int(bool(fmt_trail))
        elif isinstance(fmt_trail, (int, float)):
            try:
                fmt_trail = max(0, int(fmt_trail))
            except Exception:
                fmt_trail = None
        else:
            fmt_trail = None
        for path in sorted(file_set):
            try:
                original = path.read_text(encoding="utf-8")
            except FileNotFoundError:
                print(f"File not found: {path}", file=sys.stderr)
                continue
            formatted = format_source(original, tab_width=fmt_tabw, ensure_final_newline=fmt_final, max_trailing_blank_lines=fmt_trail)
            changed = (formatted != original)
            if changed:
                did_change = True
            # Write or report depending on mode and format
            if ns.format == 'json':
                fmt_item: dict[str, object] = {"file": str(path), "changed": changed, "written": False}
                if changed:
                    if ns.write:
                        try:
                            path.write_text(formatted, encoding="utf-8")
                            fmt_item["written"] = True
                        except Exception:
                            fmt_item["written"] = False
                    elif ns.diff:
                        import difflib
                        diff = difflib.unified_diff(
                            original.splitlines(keepends=True),
                            formatted.splitlines(keepends=True),
                            fromfile=str(path),
                            tofile=f"{path} (formatted)",
                        )
                        fmt_item["diff"] = ''.join(diff)
                results_for_json.append(fmt_item)
            else:
                if changed:
                    if ns.write:
                        path.write_text(formatted, encoding="utf-8")
                    else:
                        if ns.diff:
                            import difflib
                            diff = difflib.unified_diff(
                                original.splitlines(keepends=True),
                                formatted.splitlines(keepends=True),
                                fromfile=str(path),
                                tofile=f"{path} (formatted)",
                            )
                            sys.stdout.write(''.join(diff))
                        else:
                            # Print a minimal diff-like header + the new content to stdout
                            print(f"--- {path}")
                            print(f"+++ {path} (formatted)")
                            print(formatted, end="")
                else:
                    # No change in text mode: do nothing
                    pass
        # If JSON mode, emit report
        if ns.format == 'json':
            import json
            summary = {
                "scanned": len(results_for_json),
                "changed": sum(1 for x in results_for_json if bool(x.get("changed"))),
                "written": sum(1 for x in results_for_json if bool(x.get("written"))),
            }
            print(json.dumps({"files": results_for_json, "summary": summary}, ensure_ascii=False))
            if ns.check and did_change:
                sys.exit(1)
            return
        if ns.check and did_change:
            sys.exit(1)
    elif ns.command == "lint":
        if not ns.paths:
            # Allow --list-rules/--list-fix-macros or --explain without file paths
            if not ns.list_rules and not ns.explain and not ns.list_fix_macros and not ns.explain_macro:
                print("Usage: el lint [--fail-on=error|warning] <files...>", file=sys.stderr)
                sys.exit(2)
        # Suppressions explanation mode
        if ns.explain_suppressions:
            sup_inputs: list[tuple[str, str]] = []  # (label, content)
            if ns.paths and len(ns.paths) == 1 and ns.paths[0] == '-':
                content = sys.stdin.read()
                sup_inputs.append(("<stdin>", content))
            else:
                if not ns.paths:
                    print("Usage: el lint --explain-suppressions <files...> | '-' for stdin", file=sys.stderr)
                    sys.exit(2)
                # Build ignore list from .ellintignore and el.toml [lint.ignore]
                lint_ignore: list[str] = []
                li = Path(".ellintignore")
                if li.exists():
                    try:
                        for line in li.read_text(encoding="utf-8").splitlines():
                            s = line.strip()
                            if not s or s.startswith('#'):
                                continue
                            lint_ignore.append(s)
                    except Exception:
                        pass
                for pat in cfg.get('lint', {}).get('ignore', []) or []:
                    if isinstance(pat, str):
                        lint_ignore.append(pat)
                def _ignored(path: Path) -> bool:
                    p = path.as_posix()
                    import fnmatch as _fnm
                    return any(_fnm.fnmatch(p, pat) for pat in lint_ignore)
                # Expand directories and glob patterns
                files: list[Path] = []
                import glob as _glob
                for spec in ns.paths:
                    sp = Path(spec)
                    if sp.is_dir():
                        for f in sp.rglob('*.el'):
                            if f.is_file():
                                files.append(f)
                        continue
                    matched = [Path(x) for x in _glob.glob(spec, recursive=True)]
                    if matched:
                        files.extend([m for m in matched if m.is_file()])
                    else:
                        files.append(sp)
                # Apply ignore filters
                files = [f for f in files if not _ignored(f)]
                for p in sorted(files):
                    try:
                        txt = p.read_text(encoding='utf-8')
                    except Exception:
                        print(f"Could not read: {p}", file=sys.stderr)
                        continue
                    try:
                        label = p.resolve().as_posix()
                    except Exception:
                        # Fallback to POSIX-ified string
                        label = str(p).replace('\\', '/')
                    sup_inputs.append((label, txt))
            # Produce output
            if ns.format == 'json':
                import json
                sup_summary: dict[str, dict[str, object]] = {}
                from .linter import preprocess_source as _pre, compute_suppressions as _cs
                # Determine effective-mode from CLI flag or config
                eff_mode = (ns.effective_mode or cfg.get('lint', {}).get('disable_next_mode') or 'code')
                eff_mode = str(eff_mode).lower()
                if eff_mode not in ('code', 'physical'):
                    eff_mode = 'code'
                for label, content in sup_inputs:
                    # compute offset of leading blank lines to map back to original
                    lead_blank = 0
                    for ch in content:
                        if ch == '\n':
                            lead_blank += 1
                            continue
                        if ch == '\r':
                            continue
                        break
                    clean = _pre(content)
                    disable_on_line, disable_next, file_disable = _cs(clean)
                    # Build effective disable-next map targeting next code-bearing line
                    eff: dict[int, list[str]] = {}
                    clines = clean.splitlines()
                    total = len(clines)
                    for nline, codes in (disable_next or {}).items():
                        j = nline + 1
                        if eff_mode == 'physical':
                            if 1 <= j <= total:
                                prev = eff.get(j) or []
                                merged = sorted(set(prev).union(codes))
                                eff[j] = merged
                            continue
                        while j <= total:
                            line = clines[j - 1] if 1 <= j <= total else ""
                            if (line.strip() != "") and (not line.lstrip().startswith('#')):
                                prev = eff.get(j) or []
                                merged = sorted(set(prev).union(codes))
                                eff[j] = merged
                                break
                            j += 1
                    # Remap line numbers back to original by adding offset
                    disable_on_line_m = {str(int(k) + lead_blank): sorted(list(v)) for k, v in disable_on_line.items()}
                    disable_next_m = {str(int(k) + lead_blank): sorted(list(v)) for k, v in disable_next.items()}
                    disable_next_eff_m = {str(int(k) + lead_blank): v for k, v in eff.items()}
                    sup_summary[label] = {
                        "file_disable": sorted(list(file_disable)),
                        "disable": disable_on_line_m,
                        "disable_next": disable_next_m,
                        "disable_next_effective": disable_next_eff_m,
                    }
                print(json.dumps(sup_summary, ensure_ascii=False))
                return
            else:
                from .linter import preprocess_source as _pre, compute_suppressions as _cs
                eff_mode = (ns.effective_mode or cfg.get('lint', {}).get('disable_next_mode') or 'code')
                eff_mode = str(eff_mode).lower()
                if eff_mode not in ('code', 'physical'):
                    eff_mode = 'code'
                files_scanned = 0
                files_with_file_disable = 0
                inline_dirs_total = 0
                next_dirs_total = 0
                for label, content in sup_inputs:
                    # compute offset of leading blank lines
                    lead_blank = 0
                    for ch in content:
                        if ch == '\n':
                            lead_blank += 1
                            continue
                        if ch == '\r':
                            continue
                        break
                    clean = _pre(content)
                    disable_on_line, disable_next, file_disable = _cs(clean)
                    # Build effective disable-next map targeting next code-bearing line
                    eff: dict[int, list[str]] = {}
                    clines = clean.splitlines()
                    total = len(clines)
                    for nline, codes in (disable_next or {}).items():
                        j = nline + 1
                        if eff_mode == 'physical':
                            if 1 <= j <= total:
                                prev = eff.get(j) or []
                                merged = sorted(set(prev).union(codes))
                                eff[j] = merged
                            continue
                        while j <= total:
                            line = clines[j - 1] if 1 <= j <= total else ""
                            if (line.strip() != "") and (not line.lstrip().startswith('#')):
                                prev = eff.get(j) or []
                                merged = sorted(set(prev).union(codes))
                                eff[j] = merged
                                break
                            j += 1
                    files_scanned += 1
                    if file_disable:
                        files_with_file_disable += 1
                    inline_dirs_total += len(disable_on_line)
                    next_dirs_total += len(disable_next)
                    print(f"{label}:")
                    print(f"  file-disable: {', '.join(sorted(file_disable)) if file_disable else '(none)'}")
                    if disable_on_line:
                        print("  disable (inline):")
                        for ln in sorted(disable_on_line.keys()):
                            codes = ', '.join(sorted(disable_on_line[ln]))
                            print(f"    line {ln + lead_blank}: {codes}")
                    else:
                        print("  disable (inline): (none)")
                    if disable_next:
                        print("  disable-next:")
                        for ln in sorted(disable_next.keys()):
                            codes = ', '.join(sorted(disable_next[ln]))
                            print(f"    line {ln + lead_blank}: {codes}")
                    else:
                        print("  disable-next: (none)")
                    if eff:
                        print("  disable-next-effective:")
                        for ln in sorted(eff.keys()):
                            codes = ', '.join(eff[ln])
                            print(f"    line {ln + lead_blank}: {codes}")
                # Summary line
                print(
                    f"Summary: {files_scanned} file(s) scanned, "
                    f"{files_with_file_disable} with file-disable, "
                    f"{inline_dirs_total} inline directive line(s), "
                    f"{next_dirs_total} disable-next directive line(s)"
                )
                return
        if ns.list_fix_macros or ns.explain_macro:
            macros = {
                '@empty-branches': ['L3033','L3034','L3035','L3036','L3037'],
                '@redundant-parens': ['L3026','L3027','L3028','L3029','L3030','L3031'],
                '@style-basics': ['L3020','L3023','L3025','L3032'],
                '@all-parens-and-branches': ['L3026','L3027','L3028','L3029','L3030','L3031','L3033','L3034','L3035','L3036','L3037'],
                '@safe-default-fixes': ['L2006','L3020','L3024','L3021','L3023','L3022','L3025','L3026','L3027','L3028','L3029','L3030','L3031','L3032','L3033','L3034','L3035','L3036','L3037'],
            }
            macro_desc = {
                '@empty-branches': 'Remove empty else/elif/except/try-else/finally blocks (safely).',
                '@redundant-parens': 'Remove redundant parentheses in trivial headers and statements.',
                '@style-basics': 'Small safe style fixes: redundant bool compare, useless literal expr, double negation, redundant pass.',
                '@all-parens-and-branches': 'Combine redundant-parens and empty-branches.',
                '@safe-default-fixes': 'The default safe fixes applied when --fix is used without --fix-rules.',
            }
            if ns.explain_macro:
                m = ns.explain_macro
                if m not in macros:
                    if ns.format == 'json':
                        import json
                        print(json.dumps({"error": f"Unknown macro: {m}"}, ensure_ascii=False))
                    else:
                        print(f"Unknown macro: {m}")
                    return
                if ns.format == 'json':
                    import json
                    print(json.dumps({"macro": m, "rules": macros[m]}, ensure_ascii=False))
                else:
                    print(f"{m}: {', '.join(macros[m])}")
                    if m in macro_desc:
                        print(f"Description: {macro_desc[m]}")
                return
            else:
                if ns.format == 'json':
                    import json
                    print(json.dumps(macros, ensure_ascii=False))
                else:
                    for name in sorted(macros.keys()):
                        codes = ','.join(macros[name])
                        desc = macro_desc.get(name)
                        if desc:
                            print(f"{name}: {codes}  -  {desc}")
                        else:
                            print(f"{name}: {codes}")
                return
        if ns.list_rules:
            from .linter import get_rule_reference
            rules = get_rule_reference()
            if ns.format == 'json':
                import json
                print(json.dumps(rules, ensure_ascii=False))
            else:
                for r in rules:
                    suffix = " [fixable]" if r.get('auto_fix') else ""
                    print(f"{r['code']}: {r['description']} (default: {r['default_level']}){suffix}")
            return
        if ns.explain:
            from .linter import get_rule_reference
            rules = {r['code']: r for r in get_rule_reference()}
            info = rules.get(ns.explain)
            if ns.format == 'json':
                import json
                if info is None:
                    print(json.dumps({"error": f"Unknown rule code: {ns.explain}"}, ensure_ascii=False))
                else:
                    print(json.dumps(info, ensure_ascii=False))
            else:
                if info is None:
                    print(f"Unknown rule code: {ns.explain}")
                else:
                    print(f"{info['code']}: {info['description']} (default: {info['default_level']})")
                    # Surface auto-fix availability in text mode for convenience
                    if 'auto_fix' in info:
                        print(f"Auto-fix: {'yes' if info['auto_fix'] else 'no'}")
                    if 'hint' in info and info['hint']:
                        print(f"Hint: {info['hint']}")
                    if 'example' in info and info['example']:
                        print("Example:\n" + info['example'])
            return
        # Load ignore patterns from .ellintignore in CWD (optional)
        lint_ignore: list[str] = []
        li = Path(".ellintignore")
        if li.exists():
            try:
                for line in li.read_text(encoding="utf-8").splitlines():
                    s = line.strip()
                    if not s or s.startswith('#'):
                        continue
                    lint_ignore.append(s)
            except Exception:
                pass
        # Merge ignore from el.toml [lint.ignore]
        for pat in cfg.get('lint', {}).get('ignore', []) or []:
            if isinstance(pat, str):
                lint_ignore.append(pat)
        # Respect el.toml default fail_on if flag not provided
        def _flag_with_value_provided(name: str) -> bool:
            return any(a == name or a.startswith(name + '=') for a in provided_args)
        if (ns.fail_on == 'error') and (not _flag_with_value_provided('--fail-on')):
            fo = cfg.get('lint', {}).get('fail_on')
            if fo in ('error', 'warning'):
                ns.fail_on = fo
        # Respect el.toml default lint.quiet if flag not provided
        if (not ns.quiet) and ('--quiet' not in provided_args):
            q = cfg.get('lint', {}).get('quiet')
            if isinstance(q, bool):
                ns.quiet = q
        # Respect el.toml default lint.summary and summary_only if flags not provided
        if ('--summary' not in provided_args) and ('--summary-only' not in provided_args):
            s = cfg.get('lint', {}).get('summary')
            if isinstance(s, bool):
                ns.summary = s
            so = cfg.get('lint', {}).get('summary_only')
            if isinstance(so, bool):
                ns.summary_only = so
        # Respect el.toml default lint.color if flag not provided
        if not _flag_with_value_provided('--color'):
            c = cfg.get('lint', {}).get('color')
            if c in ('auto', 'always', 'never'):
                ns.color = c
        # Respect el.toml default lint.fix and lint.fix_rules if flags not provided
        def _flag_present(name: str) -> bool:
            return any(a == name or a.startswith(name + '=') for a in provided_args)
        if (not _flag_present('--fix')) and (not _flag_present('--fix-diff')):
            fx = cfg.get('lint', {}).get('fix')
            if isinstance(fx, bool):
                ns.fix = fx
            # Only apply fix_rules default when CLI didn't set it
            if not ns.fix_rules:
                fr = cfg.get('lint', {}).get('fix_rules')
                if isinstance(fr, list) and all(isinstance(x, str) for x in fr):
                    ns.fix_rules = ','.join(fr)
                elif isinstance(fr, str):
                    ns.fix_rules = fr
        # If summary-only is set, imply quiet output
        if ns.summary_only:
            ns.quiet = True
        # Helper: validate --fix-rules codes/macros once to inform the user about unknown entries
        known_macros = {"@empty-branches", "@redundant-parens", "@style-basics", "@all-parens-and-branches", "@safe-default-fixes"}
        known_rules = set()
        try:
            from .linter import RULES as _RULES
            known_rules = set(_RULES.keys())
        except Exception:
            known_rules = set()
        def _parse_fix_rules(spec: str | None) -> list[str] | None:
            if not spec:
                return None
            import re as _re
            toks = [r.strip() for r in _re.split(r"[\s,]+", spec) if r.strip()]
            seen_warned: set[str] = set()
            for r in toks:
                if r.startswith('@'):
                    if (r not in known_macros) and (r not in seen_warned):
                        print(f"Warning: unknown fix macro '{r}' (will be ignored)", file=sys.stderr)
                        seen_warned.add(r)
                else:
                    if (r not in known_rules) and (r not in seen_warned):
                        print(f"Warning: unknown fix rule '{r}' (will be ignored)", file=sys.stderr)
                        seen_warned.add(r)
            return toks

        # Special stdin/stdout mode for fixing when using '-' as the only path
        # Special stdin/stdout mode for fixing when using '-' as the only path
        if (ns.fix or ns.fix_diff) and ns.paths and len(ns.paths) == 1 and ns.paths[0] == '-':
            original = sys.stdin.read()
            wanted = None
            if ns.fix_rules:
                wanted = _parse_fix_rules(ns.fix_rules)
            # Respect optional lint.disable_next_mode from config
            dnm = None
            try:
                dnm = cfg.get('lint', {}).get('disable_next_mode')
            except Exception:
                dnm = None
            fixed, changed = apply_fixes(original, rules=wanted, disable_next_mode=dnm)
            if ns.fix_diff:
                import difflib
                diff = difflib.unified_diff(
                    original.splitlines(keepends=True),
                    fixed.splitlines(keepends=True),
                    fromfile='<stdin>',
                    tofile='<stdin> (fixed)'
                )
                sys.stdout.write(''.join(diff))
            else:
                # In stdin/stdout mode without diff, print fixed source
                sys.stdout.write(fixed)
            return
        # Expand globs and directories
        targets: list[Path] = []
        for pattern in ns.paths:
            p = Path(pattern)
            if p.is_dir():
                targets.extend(sorted(p.rglob("*.el")))
                continue
            import glob as _glob
            matched = [Path(x) for x in _glob.glob(pattern, recursive=True)]
            if matched:
                targets.extend([m for m in matched if m.is_file()])
            else:
                targets.append(p)
        # Apply ignore patterns
        if lint_ignore:
            def _l_ignored(path: Path) -> bool:
                p = path.as_posix()
                return any(fnmatch.fnmatch(p, pat) for pat in lint_ignore)
            targets = [t for t in targets if not _l_ignored(t)]
        had_error = False
        had_warning = False
        total_errors = 0
        total_warnings = 0
        files_with_issues: set[str] = set()
        # Prepare accumulator for JSON output if needed
        accum: list[dict[str, Any]] = []
        # Build per-rule toggles from el.toml: [lint.rules]
        rule_cfg: dict[str, bool] = {}
        if isinstance(cfg.get('lint', {}).get('rules'), dict):
            for k, v in cfg.get('lint', {}).get('rules', {}).items():
                if isinstance(k, str) and isinstance(v, bool):
                    rule_cfg[k] = v
        # Severity overrides from el.toml: [lint.levels]
        level_overrides: dict[str, str] = {}
        if isinstance(cfg.get('lint', {}).get('levels'), dict):
            for k, v in cfg.get('lint', {}).get('levels', {}).items():
                if isinstance(k, str) and v in ('error', 'warning'):
                    level_overrides[k] = v
        # Resolve color setting for text output
        def _supports_color() -> bool:
            try:
                return sys.stdout.isatty()
            except Exception:
                return False
        color_mode = ns.color
        use_color = False
        if color_mode == 'always':
            use_color = True
        elif color_mode == 'never':
            use_color = False
        else:
            use_color = _supports_color()
        # ANSI codes (simple, no Windows API detection; tests capture raw codes)
        RESET = "\x1b[0m"
        RED = "\x1b[31m"
        YELLOW = "\x1b[33m"

        # Optional parallel linting when configured and not fixing/diffing
        jobs = 1
        # CLI flag overrides config when provided
        if getattr(ns, 'jobs', None):
            try:
                jobs = max(1, int(ns.jobs))
            except Exception:
                jobs = 1
        else:
            try:
                jv = cfg.get('lint', {}).get('jobs')
                if isinstance(jv, (int, float)):
                    jobs = max(1, int(jv))
            except Exception:
                jobs = 1
        parallel_ok = (jobs > 1) and (not ns.fix) and (not ns.fix_diff)
        # If fixing, we always run sequentially; emit a small note when --jobs was provided
        if (ns.fix or ns.fix_diff) and jobs > 1:
            try:
                print("Note: --jobs is ignored when applying fixes; running sequentially.", file=sys.stderr)
            except Exception:
                pass

        # Pre-read files and handle missing ones synchronously to keep consistent stderr behavior
        to_process: list[tuple[Path, str]] = []
        for t in targets:
            try:
                src = t.read_text(encoding="utf-8")
            except FileNotFoundError:
                print(f"File not found: {t}", file=sys.stderr)
                had_error = True
                continue
            to_process.append((t, src))

        # Pre-parse each file to reuse AST and suppressions
        from .lexer import Lexer as _Lexer
        from .parser import Parser as _Parser
        def _prepare(arg: tuple[Path, str]) -> tuple[Path, Any, Any]:
            pt, text = arg
            cleaned = preprocess_source(text)
            suppressions = compute_suppressions(cleaned)
            toks = _Lexer(cleaned).lex()
            prog = _Parser(toks).parse()
            return (pt, prog, suppressions)

        prepared: list[tuple[Path, Any, Any]] = []
        pre_results: dict[Path, list] = {}
        for tp in to_process:
            try:
                prepared.append(_prepare(tp))
            except Exception as e:
                # Fall back to per-source lint if parsing fails
                pt, src = tp
                di = lint_source(src, str(pt), rules=rule_cfg if rule_cfg else None)
                prepared.append((pt, None, None))
                pre_results[pt] = di

        def _lint_prepared(arg: tuple[Path, Any, Any]) -> tuple[Path, list]:
            pt, prog, sup = arg
            if prog is None:
                return (pt, pre_results.get(pt, []))
            di = lint_ast(prog, str(pt), rules=rule_cfg if rule_cfg else None, suppressions=sup)
            return (pt, di)

        results: dict[Path, list] = {}
        if parallel_ok and prepared:
            with _fut.ThreadPoolExecutor(max_workers=jobs) as ex:
                futs = {ex.submit(_lint_prepared, item): item[0] for item in prepared}
                for f in _fut.as_completed(futs):
                    pt, di = f.result()
                    results[pt] = di
        # Fallback to sequential (also used when fixing/diffing)
        for idx, (t, src) in enumerate(to_process):
            if not parallel_ok:
                # Optionally apply conservative fixes before linting (sequential only)
                fixed_changed = False
                if ns.fix or ns.fix_diff:
                    wanted = None
                    if ns.fix_rules:
                        wanted = _parse_fix_rules(ns.fix_rules)
                    dnm = None
                    try:
                        dnm = cfg.get('lint', {}).get('disable_next_mode')
                    except Exception:
                        dnm = None
                    # Provide precomputed context to avoid recomputing preprocess/suppressions
                    try:
                        pt2, prog2, sup2 = prepared[idx]
                        # Recompute lead_blank offset similar to fixer
                        lead_blank = 0
                        for ch in src:
                            if ch == '\n':
                                lead_blank += 1
                                continue
                            if ch == '\r':
                                continue
                            break
                        precomp = None
                        if sup2 is not None:
                            # prepared[idx] contains cleaned source only implicitly; reconstruct
                            # by preprocessing here once to pass alongside suppressions
                            cleaned_src = preprocess_source(src)
                            precomp = (cleaned_src, sup2[0], sup2[1], sup2[2], lead_blank)
                        new_src, changed = apply_fixes(src, rules=wanted, disable_next_mode=dnm, _precomputed=precomp)
                    except Exception:
                        new_src, changed = apply_fixes(src, rules=wanted, disable_next_mode=dnm)
                    if changed:
                        fixed_changed = True
                        if ns.fix_diff:
                            import difflib
                            diff = difflib.unified_diff(
                                src.splitlines(keepends=True),
                                new_src.splitlines(keepends=True),
                                fromfile=str(t),
                                tofile=f"{t} (fixed)",
                            )
                            sys.stdout.write(''.join(diff))
                            # Do not write; do not replace 'src' so lint runs on original content
                        else:
                            try:
                                t.write_text(new_src, encoding="utf-8")
                                src = new_src
                            except Exception:
                                pass
                # Reuse prepared AST and suppressions when available
                try:
                    # If we changed the source (and wrote it), don't reuse the pre-parsed AST
                    if fixed_changed and not ns.fix_diff:
                        diags = lint_source(src, str(t), rules=rule_cfg if rule_cfg else None)
                    else:
                        pt2, prog2, sup2 = prepared[idx]
                        if prog2 is not None:
                            diags = lint_ast(prog2, str(t), rules=rule_cfg if rule_cfg else None, suppressions=sup2)
                        else:
                            diags = pre_results.get(t, [])
                except Exception:
                    diags = lint_source(src, str(t), rules=rule_cfg if rule_cfg else None)
            else:
                diags = results.get(t, [])
            # Apply severity overrides
            if level_overrides:
                for d in diags:
                    if d.code in level_overrides:
                        d.level = level_overrides[d.code]
            if ns.format == 'json':
                import json
                for d in diags:
                    accum.append({
                        'filename': d.filename,
                        'line': d.line,
                        'level': d.level,
                        'code': d.code,
                        'message': d.message,
                    })
                if any(d.level == 'error' for d in diags):
                    had_error = True
                if any(d.level == 'warning' for d in diags):
                    had_warning = True
                for d in diags:
                    if d.level == 'error':
                        total_errors += 1
                    elif d.level == 'warning':
                        total_warnings += 1
                if diags:
                    files_with_issues.add(str(t))
            else:
                for d in diags:
                    if not ns.quiet:
                        if use_color:
                            color = RED if d.level == 'error' else YELLOW
                            print(f"{d.filename}:{d.line}: {color}{d.level}{RESET} {d.code}: {d.message}")
                        else:
                            print(f"{d.filename}:{d.line}: {d.level} {d.code}: {d.message}")
                    if d.level == 'error':
                        had_error = True
                        total_errors += 1
                    if d.level == 'warning':
                        had_warning = True
                        total_warnings += 1
                if diags:
                    files_with_issues.add(str(t))
        # If JSON format was requested, print accumulated diagnostics
        if ns.format == 'json':
            import json
            # Build summary if requested
            if ns.json_summary or ns.json_summary_only:
                by_level: dict[str, int] = {'error': 0, 'warning': 0}
                by_code: dict[str, int] = {}
                by_file: dict[str, dict[str, int]] = {}
                for d in accum:
                    lvl = d.get('level', 'warning')
                    by_level[lvl] = by_level.get(lvl, 0) + 1
                    code = d.get('code')
                    if code:
                        by_code[code] = by_code.get(code, 0) + 1
                    fn = d.get('filename', '<stdin>')
                    ent = by_file.get(fn) or {'error': 0, 'warning': 0, 'total': 0}
                    ent[lvl] = ent.get(lvl, 0) + 1
                    ent['total'] += 1
                    by_file[fn] = ent
                summary = {
                    'by_level': by_level,
                    'by_code': by_code,
                    'by_file': by_file,
                    'total': len(accum),
                }
                if ns.json_summary_only:
                    print(json.dumps(summary, ensure_ascii=False))
                else:
                    out = {'diagnostics': accum, 'summary': summary}
                    print(json.dumps(out, ensure_ascii=False))
            else:
                print(json.dumps(accum, ensure_ascii=False))
        else:
            # Text mode summary line (quiet, summary, or summary-only)
            if ns.quiet or ns.summary or ns.summary_only:
                if use_color:
                    summary_line = (
                        f"Summary: {RED}{total_errors} error(s){RESET}, "
                        f"{YELLOW}{total_warnings} warning(s){RESET}, "
                        f"{len(files_with_issues)} file(s) with issues"
                    )
                else:
                    summary_line = (
                        f"Summary: {total_errors} error(s), {total_warnings} warning(s), {len(files_with_issues)} file(s) with issues"
                    )
                print(summary_line)
        if had_error or (had_warning and ns.fail_on == 'warning'):
            sys.exit(1)
    elif ns.command == "cache":
        # Currently only supports: el cache [paths...]  -> clean cache directories
        # If no paths are provided, operate from current working directory.
        import shutil
        from typing import Iterable

        targets: list[Path] = []
        # Compat: if user provided a single positional after 'cache', argparse captured it as 'file'
        if (not ns.paths) and getattr(ns, 'file', None):
            ns.paths = [ns.file]
        if ns.paths:
            for spec in ns.paths:
                p = Path(spec)
                targets.append(p)
        else:
            targets.append(Path.cwd())

        def _find_cache_dirs(base: Path) -> Iterable[Path]:
            try:
                if base.is_file():
                    # Remove cache for the file's directory if present
                    d = base.parent / "__elcache__"
                    if d.exists() and d.is_dir():
                        yield d
                    return
                # base is a directory: search recursively for __elcache__
                # Include base/__elcache__ if directly under base
                d0 = base / "__elcache__"
                if d0.exists() and d0.is_dir():
                    yield d0
                # Now find any nested ones
                for d in base.rglob("__elcache__"):
                    try:
                        if d.exists() and d.is_dir():
                            yield d
                    except Exception:
                        continue
            except Exception:
                return

        removed_dirs: list[str] = []
        removed_files = 0
        failed: list[str] = []
        seen: set[str] = set()
        for t in targets:
            for d in _find_cache_dirs(t):
                key = str(d.resolve()) if d.exists() else str(d)
                if key in seen:
                    continue
                seen.add(key)
                try:
                    # Count files before removal (best-effort)
                    try:
                        removed_files += sum(1 for _ in d.rglob('*'))
                    except Exception:
                        pass
                    shutil.rmtree(d, ignore_errors=False)
                    removed_dirs.append(key)
                except Exception:
                    failed.append(key)
                    # Best-effort: continue cleaning other directories
                    continue

        if ns.format == 'json':
            import json as _json
            print(_json.dumps({
                "action": "cache.clean",
                "targets": [str(x) for x in targets],
                "removed_dirs": removed_dirs,
                "removed_files": removed_files,
                "failed": failed,
            }, ensure_ascii=False))
        else:
            if removed_dirs:
                print(f"Removed {len(removed_dirs)} cache directorie(s), ~{removed_files} file(s)")
                for p in removed_dirs:
                    print(f" - {p}")
            else:
                print("No __elcache__ directories found")
            if failed:
                print(f"Failed to remove {len(failed)} directorie(s):")
                for p in failed:
                    print(f" ! {p}")
        # Exit code: 0 when nothing failed; 1 when some removals failed
        if failed:
            sys.exit(1)
    else:
        repl()


if __name__ == "__main__":
    main()
