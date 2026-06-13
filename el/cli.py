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
except ImportError:
    try:
        import tomli as tomllib  # type: ignore  # pip install tomli for 3.9/3.10
    except ImportError:
        tomllib = None  # type: ignore
import fnmatch


def _build_help_subparsers() -> dict[str, argparse.ArgumentParser]:
    """Help-only subparsers for consistent per-command help output.

    Backward-compatible: main parsing still happens on the top-level parser.
    """
    root = argparse.ArgumentParser(
        prog="el",
        add_help=False,
        formatter_class=argparse.RawTextHelpFormatter,
        description="EL (Easy Language) interpreter",
    )
    subs = root.add_subparsers(dest="command")

    # run
    p_run = subs.add_parser(
        "run",
        help="Run an EL program",
        formatter_class=argparse.RawTextHelpFormatter,
        description="Run an EL program using the interpreter (default) or experimental VM.",
    )
    p_run.add_argument("file", help="Source file to run")
    p_run.add_argument("-I", "--path", action="append", help="Add a directory to module search path (can be used multiple times)")
    p_run.add_argument("--engine", choices=["interp", "vm"], default="interp", help="Execution engine: interp|vm")
    p_run.add_argument("--opt", action="store_true", help="Enable basic AST optimizations (constant folding)")
    p_run.add_argument("--ir-opt", action="store_true", help="Enable simple IR peephole optimization (VM)")
    # Disassembly
    p_run.add_argument("--disasm", action="store_true", help="Print IR disassembly before execution (VM)")
    p_run.add_argument("--disasm-consts", action="store_true")
    p_run.add_argument("--disasm-color", action="store_true")
    p_run.add_argument("--disasm-no-color", action="store_true")
    p_run.add_argument("--disasm-legend", action="store_true")
    p_run.add_argument("--disasm-loc", choices=["show","hide"])
    p_run.add_argument("--disasm-repr-limit", type=int)
    p_run.add_argument("--disasm-columns", action="store_true")
    p_run.add_argument("--disasm-blocks", action="store_true")
    p_run.add_argument("--disasm-style", choices=["compact","columns","blocks","columns+legend","blocks+columns"])
    p_run.add_argument("--disasm-no-columns", action="store_true")
    p_run.add_argument("--disasm-no-blocks", action="store_true")
    p_run.add_argument("--disasm-out")
    # Debugger
    p_run.add_argument("--debug", action="store_true", help="Interactive debugger: breakpoints, step/next/continue")
    p_run.add_argument("--break", dest="breakpoints", action="append", help="Breakpoint(s). Use :line or file:line. Can be used multiple times or comma-separated.")
    p_run.add_argument("--debug-commands", help="Semicolon- or comma-separated debugger commands for non-interactive runs (e.g., 'c;n;c').")
    p_run.add_argument("--debug-commands-file", help="Path to a file containing debugger commands (semicolon- or comma-separated).")
    p_run.add_argument("--debug-commands-wait", action="store_true", help=(
        "When using --engine vm with --debug-json, attempt to read a line of commands from stdin at each pause before continuing. "
        "TTY-only safeguard to avoid blocking in CI: waits only when stdin and stderr are TTYs."))
    p_run.add_argument("--debug-json", action="store_true", help="Emit debugger pause events as JSONL on stderr (machine-readable).")
    p_run.add_argument("--debug-json-verbose", action="store_true", help="Emit extra fields in debugger JSON events (frames, locals).")
    p_run.add_argument("--debug-json-names", action="store_true", help="When using --engine vm with --debug-json-verbose, include named locals and upvalues where available.")
    p_run.add_argument("--debug-json-out", help="When using --debug-json, also write pause events to this file (JSONL); stderr emission remains enabled.")
    p_run.add_argument("--debug-json-paths", choices=["native","posix"], help="Normalize file paths in debugger JSON events (default: native)")
    # Trace
    p_run.add_argument("--trace", action="store_true")
    p_run.add_argument("--trace-verbose", action="store_true")
    p_run.add_argument("--trace-locals", action="store_true")
    p_run.add_argument("--trace-upvalues", action="store_true")
    p_run.add_argument("--trace-upvalues-names", action="store_true")
    p_run.add_argument("--trace-repr-limit", type=int)
    p_run.add_argument("--trace-every", type=int)
    p_run.add_argument("--trace-every-ms", type=int)
    p_run.add_argument("--trace-labels", action="store_true")
    p_run.add_argument("--trace-src", action="store_true")
    p_run.add_argument("--trace-json", action="store_true")
    p_run.add_argument("--trace-json-lite", action="store_true")
    p_run.add_argument("--trace-out")
    p_run.add_argument("--trace-gzip", action="store_true")
    p_run.add_argument("--trace-max-bytes", type=int)
    p_run.add_argument("--trace-rotate-keep", type=int)
    p_run.add_argument("--trace-rotate-interval")
    p_run.add_argument("--trace-filter")
    p_run.add_argument("--trace-tag")
    p_run.add_argument("--trace-json-filter")
    p_run.add_argument("--no-trace", action="store_true")
    # Profile
    p_run.add_argument("--profile-vm", action="store_true")
    p_run.add_argument("--no-profile-vm", action="store_true")
    p_run.add_argument("--profile-vm-json", action="store_true")
    p_run.add_argument("--profile-vm-top", type=int)
    p_run.add_argument("--profile-vm-out")
    p_run.add_argument("--profile-vm-categories", action="store_true")
    p_run.add_argument("--profile-vm-export", choices=["speedscope","chrome","collapsed","csv"])
    p_run.add_argument("--profile-vm-export-out")
    p_run.add_argument("--profile-vm-min-pct", type=float)
    p_run.add_argument("--profile-vm-min-count", type=int)
    p_run.add_argument("--profile-vm-sort", choices=["name","count"])
    p_run.add_argument("--profile-vm-order", choices=["asc","desc"])
    p_run.add_argument("--profile-vm-quiet-summary", action="store_true")
    # Caches runtime toggles and config
    p_run.add_argument("--no-ast-cache", action="store_true")
    p_run.add_argument("--ast-cache", action="store_true")
    p_run.add_argument("--no-bc-cache", action="store_true")
    p_run.add_argument("--bc-cache", action="store_true")
    p_run.add_argument("--config")

    # fmt
    p_fmt = subs.add_parser(
        "fmt",
        help="Format EL source files",
        formatter_class=argparse.RawTextHelpFormatter,
        description="Format EL source files.",
    )
    p_fmt.add_argument("paths", nargs="*", help="Files/globs")
    p_fmt.add_argument("--write", action="store_true")
    p_fmt.add_argument("--check", action="store_true")
    p_fmt.add_argument("--diff", action="store_true")
    p_fmt.add_argument("--stdin", action="store_true")
    p_fmt.add_argument("--format", choices=["text","json"], default="text")
    p_fmt.add_argument("--config")

    # lint
    p_lint = subs.add_parser(
        "lint",
        help="Lint EL files",
        formatter_class=argparse.RawTextHelpFormatter,
        description="Lint EL source files with optional auto-fixes.",
    )
    p_lint.add_argument("paths", nargs="*", help="Files/globs")
    p_lint.add_argument("--fix", action="store_true")
    p_lint.add_argument("--fix-diff", action="store_true")
    p_lint.add_argument("--dry-run", action="store_true", help="Alias for --fix-diff")
    p_lint.add_argument("--fix-rules")
    p_lint.add_argument("--fail-on", choices=["error","warning"], default="error")
    p_lint.add_argument("--format", choices=["text","json"], default="text")
    p_lint.add_argument("--json-summary", action="store_true")
    p_lint.add_argument("--json-summary-only", action="store_true")
    p_lint.add_argument("--quiet", action="store_true")
    p_lint.add_argument("--summary", action="store_true")
    p_lint.add_argument("--summary-only", action="store_true")
    p_lint.add_argument("--list-rules", action="store_true")
    p_lint.add_argument("--explain")
    p_lint.add_argument("--list-fix-macros", action="store_true")
    p_lint.add_argument("--explain-macro")
    p_lint.add_argument("--explain-suppressions", action="store_true")
    p_lint.add_argument("--effective-mode", choices=["code","physical"])
    p_lint.add_argument("--color", choices=["auto","always","never"], default="auto")
    p_lint.add_argument("--jobs", type=int)
    p_lint.add_argument("--config")

    # cache
    p_cache = subs.add_parser(
        "cache",
        help="Inspect or clean caches",
        formatter_class=argparse.RawTextHelpFormatter,
        description="Inspect or clean EL caches under __elcache__/",
    )
    p_cache.add_argument("paths", nargs="*", help="Directories or files (to find sibling __elcache__)")
    p_cache.add_argument("--cache-status", action="store_true")
    p_cache.add_argument("--cache-dry-run", action="store_true")
    p_cache.add_argument("--cache-prune", action="store_true")
    p_cache.add_argument("--cache-clean", action="store_true")
    p_cache.add_argument("--cache-exts", help="Comma-separated list of cache extensions to target (elc,elbc)")
    p_cache.add_argument("--format", choices=["text","json"], default="text")

    return {"run": p_run, "fmt": p_fmt, "lint": p_lint, "cache": p_cache}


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
    """
    Start the REPL (Read-Eval-Print Loop).

    Tries to use enhanced REPL if prompt_toolkit is available,
    otherwise falls back to basic REPL.
    """
    # Check if enhanced REPL should be used
    use_enhanced = os.environ.get('EL_BASIC_REPL') != '1'

    if use_enhanced:
        try:
            from .repl_enhanced import EnhancedREPL
            repl_instance = EnhancedREPL(use_prompt_toolkit=True)
            repl_instance.run()
            return
        except ImportError:
            # Fall back to basic REPL if prompt_toolkit not available
            pass
        except Exception as e:
            print(f"Warning: Enhanced REPL failed ({e}), using basic mode.", file=sys.stderr)

    # Basic REPL (original implementation)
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
    _print_top_help = False

    # Contextual help (backward-compatible)
    def _print_command_help(cmd: str) -> None:
        subparsers = _build_help_subparsers()
        p = subparsers.get(cmd)
        if p is not None:
            p.print_help()
        else:
            print(f"Unknown command: {cmd}")

    if provided_args:
        if provided_args[0] == 'help' and len(provided_args) > 1 and provided_args[1] in ("run","fmt","lint","cache"):
            _print_command_help(provided_args[1])
            return
        if provided_args[0] == 'help' and len(provided_args) == 1:
            # Defer to after parser is constructed to render full help
            _print_top_help = True
        if provided_args[0] in ("run","fmt","lint","cache") and any(a in ("-h","--help") for a in provided_args[1:]):
            _print_command_help(provided_args[0])
            return

    # When a subcommand is used, validate that only its flags are present by parsing
    # with the corresponding subparser. Strict by default; set EL_RELAXED_SUBCOMMANDS=1
    # to downgrade invalid flags to warnings (compatibility mode).
    def _validate_subcommand_args_if_any(args: list[str]) -> None:
        if not args:
            return
        cmd = args[0]
        if cmd not in ("run", "fmt", "lint", "cache"):
            return
        sub_map = _build_help_subparsers()
        p = sub_map.get(cmd)
        if p is None:
            return
        # Parse sub-slice and separate unknowns to support a compatibility warning.
        # Strict by default; opt-out:
        #  - EL_RELAXED_SUBCOMMANDS=1 -> warnings instead of errors
        #  - EL_STRICT_SUBCOMMANDS=0  -> warnings (legacy env)
        try:
            _ns_sub, unknown = p.parse_known_args(args[1:])
        except SystemExit as e:
            # Subparser fatal (e.g., missing required positional) -> show help and exit
            p.print_help()
            sys.exit(e.code)
        if unknown:
            global_flags = {"--version-json", "--print-config", "--print-config-effective", "--config", "-I", "--path"}
            stray = [u for u in unknown if u.startswith('-') and u not in global_flags]
            if stray:
                # Determine strictness: default strict unless relaxed env is set
                relaxed = os.getenv('EL_RELAXED_SUBCOMMANDS')
                strict_env = os.getenv('EL_STRICT_SUBCOMMANDS')
                is_relaxed = bool(relaxed and str(relaxed).strip().lower() not in ("", "0", "false", "no", "off"))
                strict_off = bool(strict_env is not None and str(strict_env).strip().lower() in ("", "0", "false", "no", "off"))
                is_strict = not (is_relaxed or strict_off)
                if is_strict:
                    print(
                        (
                            f"Error: flag(s) {', '.join(stray)} are not valid for '{cmd}'. "
                            "Set EL_RELAXED_SUBCOMMANDS=1 to allow compatibility. "
                            f"See 'el help {cmd}'."
                        ),
                        file=sys.stderr,
                    )
                    p.print_help()
                    sys.exit(2)
                else:
                    print(
                        (
                            f"Warning: flag(s) {', '.join(stray)} may not apply to '{cmd}'. "
                            "Compatibility mode active (EL_RELAXED_SUBCOMMANDS=1 or EL_STRICT_SUBCOMMANDS=0). "
                            f"See 'el help {cmd}'."
                        ),
                        file=sys.stderr,
                    )

    _validate_subcommand_args_if_any(provided_args)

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
    parser.add_argument("command", nargs="?", help="Command to run: run|fmt|lint|cache. Empty for REPL.")
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("--version-json", action="store_true", help="Print version details as JSON and exit")
    parser.add_argument("--print-config", action="store_true", help="Print loaded config and environment as JSON and exit")
    parser.add_argument("--print-config-effective", action="store_true", help="Print resolved effective settings (selected flags after precedence) as JSON and exit")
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
    # Debugger (run)
    parser.add_argument("--debug", action="store_true", help="When 'run': interactive debugger with breakpoints and stepping")
    parser.add_argument("--break", dest="breakpoints", action="append", help="When 'run': breakpoint(s). Use :line or file:line. Repeatable or comma-separated")
    parser.add_argument("--debug-commands", help="When 'run': feed non-interactive debugger commands, e.g. 'c;n;c'")
    parser.add_argument("--debug-commands-file", help="When 'run': read debugger commands from a file (semicolon- or comma-separated)")
    parser.add_argument("--debug-commands-wait", action="store_true", help=(
        "When 'run' with --engine vm and --debug-json, attempt to read a line of commands from stdin at each pause before continuing. "
        "TTY-only safeguard to avoid blocking in CI: waits only when stdin and stderr are TTYs."))
    parser.add_argument("--debug-json", action="store_true", help="When 'run': emit debugger pause events as JSONL on stderr")
    parser.add_argument("--debug-json-verbose", action="store_true", help="When 'run': include frames and locals in debugger JSON events")
    parser.add_argument("--debug-json-names", action="store_true", help="When 'run' with --engine vm and --debug-json-verbose, include named locals and upvalues where available")
    parser.add_argument("--debug-json-out", help="When 'run' with --debug-json, also tee pause events to this file (JSONL)")
    parser.add_argument("--debug-json-paths", choices=["native","posix"], help="When 'run': normalize file paths in debugger JSON events (default: native)")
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

    # Cache maintenance flags (apply to 'cache' command)
    parser.add_argument("--cache-status", action="store_true", help="For 'cache': list __elcache__ directories and their sizes, do not delete")
    parser.add_argument("--cache-dry-run", action="store_true", help="For 'cache': do not delete, only report what would be removed")
    parser.add_argument("--cache-prune", action="store_true", help="For 'cache': remove only stale cache files (older EL/Python versions)")
    parser.add_argument("--cache-clean", action="store_true", help="For 'cache': remove entire __elcache__ directories (default when not pruning)")
    parser.add_argument("--cache-exts", help="For 'cache': comma-separated list of cache extensions to target (e.g., elc,elbc). Default: both")

    # parse_intermixed_args (Python 3.7+) correctly handles positionals interleaved
    # with option values — e.g. "run --engine vm ... --debug-commands c prog.el".
    # Plain parse_args in Python 3.9 fails to assign the trailing positional.
    ns = parser.parse_intermixed_args(argv)
    if _print_top_help:
        parser.print_help()
        return
    # Validate command (done manually to avoid Python 3.9 nargs="?"+choices argparse bugs)
    _valid_commands = {"run", "fmt", "lint", "cache"}
    if ns.command is not None and ns.command not in _valid_commands:
        parser.error(f"argument command: invalid choice: {ns.command!r} (choose from {', '.join(sorted(_valid_commands))})")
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

    # Early exit: --version-json
    if getattr(ns, 'version_json', False):
        import json as _json
        py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
        out = {
            "action": "version",
            "el_version": VERSION,
            "python": {"tag": py_tag, "version": sys.version},
        }
        print(_json.dumps(out, ensure_ascii=False))
        return

    # Early exit: --print-config
    if getattr(ns, 'print_config', False):
        import json as _json
        env_subset = {k: v for k, v in os.environ.items() if k.startswith('EL_')}
        py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
        out = {
            "action": "print-config",
            "config_path": str(cfg_path),
            "config_exists": cfg_path.exists(),
            "config": cfg,
            "env": env_subset,
            "args": provided_args,
            "meta": {"el_version": VERSION, "python": {"tag": py_tag, "version": sys.version}},
        }
        print(_json.dumps(out, ensure_ascii=False))
        return

    # Early exit: --print-config-effective
    if getattr(ns, 'print_config_effective', False):
        import json as _json

        def _cfg_get(path: list[str], default=None):
            cur: Any = cfg
            for k in path:
                if not isinstance(cur, dict) or k not in cur:
                    return default
                cur = cur[k]
            return cur

        # Cache effective toggles (env > CLI > config)
        env_ast_disable = os.getenv('EL_DISABLE_AST_CACHE')
        env_bc_disable = os.getenv('EL_DISABLE_BC_CACHE')
        cfg_ast_disable = bool(_cfg_get(['cache','disable'], False))
        cfg_bc_disable = bool(_cfg_get(['cache','bc_disable'], False))
        cli_ast_disable = bool(getattr(ns, 'no_ast_cache', False))
        cli_ast_enable = bool(getattr(ns, 'ast_cache', False))
        cli_bc_disable = bool(getattr(ns, 'no_bc_cache', False))
        cli_bc_enable = bool(getattr(ns, 'bc_cache', False))

        def _resolve_cache(disable_env, cli_disable, cli_enable, cfg_disable):
            if disable_env and str(disable_env) not in ('', '0', 'false', 'False'):
                return False
            if cli_disable:
                return False
            if cli_enable:
                return True
            return not cfg_disable

        ast_cache_enabled = _resolve_cache(env_ast_disable, cli_ast_disable, cli_ast_enable, cfg_ast_disable)
        bc_cache_enabled = _resolve_cache(env_bc_disable, cli_bc_disable, cli_bc_enable, cfg_bc_disable)

        # Trace/profile/disasm effective
        cfg_trace_enable = bool(_cfg_get(['trace','enable'], False))
        cfg_profile_enable = bool(_cfg_get(['profile','enable'], False))
        cfg_disasm_legend = bool(_cfg_get(['disasm','legend'], False))
        cfg_disasm_repr_limit = _cfg_get(['disasm','repr_limit'], 120)
        cfg_disasm_loc = _cfg_get(['disasm','loc'], True)
        cli_trace = bool(getattr(ns, 'trace', False))
        cli_no_trace = bool(getattr(ns, 'no_trace', False))
        cli_profile = bool(getattr(ns, 'profile_vm', False))
        cli_no_profile = bool(getattr(ns, 'no_profile_vm', False))
        cli_disasm = bool(getattr(ns, 'disasm', False))
        cli_disasm_legend = bool(getattr(ns, 'disasm_legend', False))
        cli_disasm_loc = getattr(ns, 'disasm_loc', None)
        cli_engine = getattr(ns, 'engine', 'interp')

        def _resolve_bool(cfg_default: bool, cli_on: bool, cli_off: bool) -> bool:
            if cli_off:
                return False
            if cli_on:
                return True
            return cfg_default

        trace_enabled = _resolve_bool(cfg_trace_enable, cli_trace, cli_no_trace)
        profile_enabled = _resolve_bool(cfg_profile_enable, cli_profile, cli_no_profile)
        disasm_enabled = cli_disasm
        disasm_loc_mode = 'show' if (cli_disasm_loc == 'show' or (cli_disasm_loc is None and cfg_disasm_loc)) else 'hide'

        # Lint effective basics (prefer CLI only if explicitly provided)
        def _cli_flag_present(flag: str) -> bool:
            return any(a == flag for a in provided_args)

        fail_on = (ns.fail_on if _cli_flag_present('--fail-on') else (_cfg_get(['lint','fail_on'], 'error') or 'error'))
        color = (ns.color if _cli_flag_present('--color') else (_cfg_get(['lint','color'], 'auto') or 'auto'))
        jobs = (ns.jobs if _cli_flag_present('--jobs') else _cfg_get(['lint','jobs'], None))
        fix = (bool(ns.fix) if _cli_flag_present('--fix') else bool(_cfg_get(['lint','fix'], False)))
        fix_rules = (ns.fix_rules if _cli_flag_present('--fix-rules') else _cfg_get(['lint','fix_rules'], None))

        def _src_env_cli_cfg_default(env_set: bool, cli_present: bool, cfg_present: bool, default_used: bool) -> str:
            if env_set:
                return 'env'
            if cli_present:
                return 'cli'
            if cfg_present:
                return 'config'
            return 'default'

        src_cache_ast = _src_env_cli_cfg_default(
            env_set=bool(env_ast_disable and str(env_ast_disable) not in ('', '0', 'false', 'False')),
            cli_present=(cli_ast_disable or cli_ast_enable),
            cfg_present=('cache' in cfg and 'disable' in cfg.get('cache', {})),
            default_used=('cache' not in cfg or 'disable' not in cfg.get('cache', {})),
        )
        src_cache_bc = _src_env_cli_cfg_default(
            env_set=bool(env_bc_disable and str(env_bc_disable) not in ('', '0', 'false', 'False')),
            cli_present=(cli_bc_disable or cli_bc_enable),
            cfg_present=('cache' in cfg and 'bc_disable' in cfg.get('cache', {})),
            default_used=('cache' not in cfg or 'bc_disable' not in cfg.get('cache', {})),
        )

        src_lint_fail_on = 'cli' if _cli_flag_present('--fail-on') else ('config' if _cfg_get(['lint','fail_on'], None) is not None else 'default')
        src_lint_color = 'cli' if _cli_flag_present('--color') else ('config' if _cfg_get(['lint','color'], None) is not None else 'default')
        src_lint_jobs = 'cli' if _cli_flag_present('--jobs') else ('config' if _cfg_get(['lint','jobs'], None) is not None else 'default')
        src_lint_fix = 'cli' if _cli_flag_present('--fix') else ('config' if _cfg_get(['lint','fix'], None) is not None else 'default')
        src_lint_fix_rules = 'cli' if _cli_flag_present('--fix-rules') else ('config' if _cfg_get(['lint','fix_rules'], None) is not None else 'default')

        src_run_engine = 'cli' if _cli_flag_present('--engine') else 'default'
        src_run_trace = 'cli' if (_cli_flag_present('--trace') or _cli_flag_present('--no-trace')) else ('config' if _cfg_get(['trace','enable'], None) is not None else 'default')
        src_run_profile = 'cli' if (_cli_flag_present('--profile-vm') or _cli_flag_present('--no-profile-vm')) else ('config' if _cfg_get(['profile','enable'], None) is not None else 'default')
        src_run_disasm = 'cli' if _cli_flag_present('--disasm') else 'default'
        src_run_disasm_loc = 'cli' if _cli_flag_present('--disasm-loc') else ('config' if _cfg_get(['disasm','loc'], None) is not None else 'default')

        py_tag = f"py{sys.version_info.major}{sys.version_info.minor}"
        out = {
            "action": "print-config-effective",
            "meta": {"el_version": VERSION, "python": {"tag": py_tag, "version": sys.version}},
            "cache": {
                "ast_cache_enabled": ast_cache_enabled,
                "bc_cache_enabled": bc_cache_enabled,
                "env": {
                    "EL_DISABLE_AST_CACHE": os.getenv('EL_DISABLE_AST_CACHE'),
                    "EL_DISABLE_BC_CACHE": os.getenv('EL_DISABLE_BC_CACHE'),
                },
                "config": {"disable": cfg_ast_disable, "bc_disable": cfg_bc_disable},
                "cli": {
                    "no_ast_cache": cli_ast_disable,
                    "ast_cache": cli_ast_enable,
                    "no_bc_cache": cli_bc_disable,
                    "bc_cache": cli_bc_enable,
                },
            },
            "run": {
                "engine": cli_engine,
                "trace": trace_enabled,
                "profile_vm": profile_enabled,
                "disasm": {
                    "enable": disasm_enabled,
                    "legend": bool(cli_disasm_legend or (cfg_disasm_legend and not getattr(ns, 'disasm_no_color', False))),
                    "repr_limit": cfg_disasm_repr_limit if getattr(ns, 'disasm_repr_limit', None) is None else getattr(ns, 'disasm_repr_limit'),
                    "loc": disasm_loc_mode,
                },
            },
            "lint": {
                "fail_on": fail_on,
                "color": color,
                "jobs": jobs,
                "fix": fix,
                "fix_rules": fix_rules,
            },
            "source": {
                "cache": {"ast_cache_enabled": src_cache_ast, "bc_cache_enabled": src_cache_bc},
                "run": {"engine": src_run_engine, "trace": src_run_trace, "profile_vm": src_run_profile, "disasm": {"enable": src_run_disasm, "loc": src_run_disasm_loc}},
                "lint": {"fail_on": src_lint_fail_on, "color": src_lint_color, "jobs": src_lint_jobs, "fix": src_lint_fix, "fix_rules": src_lint_fix_rules},
            },
        }
        print(_json.dumps(out, ensure_ascii=False))
        return

    # 'file' positional was removed to fix Python 3.9 argparse nargs distribution bug.
    # Ensure ns.file is always set from paths[0] for commands that use it (run, lint, fmt).
    if not getattr(ns, 'file', None) and ns.paths:
        ns.file = ns.paths[0]

    if ns.command == "run":
        from .cli_run import handle_run
        handle_run(ns, cfg, provided_args, VERSION)
        return
    elif ns.command == "fmt":
        from .cli_fmt import handle_fmt
        handle_fmt(ns, cfg)
        return
    elif ns.command == "lint":
        from .cli_lint import handle_lint
        handle_lint(ns, cfg, provided_args)
        return
    elif ns.command == "cache":
        from .cli_cache import handle_cache
        handle_cache(ns, VERSION)
    else:
        repl()


if __name__ == "__main__":
    main()
