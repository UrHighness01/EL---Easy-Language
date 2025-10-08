<div align="center">

<h1>EL — Easy Language</h1>
<p>Compact, readable syntax with practical tooling to help you write clear, correct code. Functions, classes (single inheritance, implicit self, super()), exceptions, with‑statements, comprehensions, and pattern matching.</p>
<p><b>Project state:</b> Maturing language with real tooling and <b>1046 passing tests</b>. Aims for Python‑level ergonomics with a simpler surface; APIs may evolve before 1.0.</p>

## 🎉 Recent Updates

**Core Interpreter Feature-Complete!** All core tests passing with zero failures.

**New Python 3.8+ Features:**
- ✅ **Walrus operator (`:=`)** - Assignment expressions with proper function-scope semantics (PEP 572)
- ✅ **Positional-only parameters** - Function parameters before `/` are positional-only (PEP 570)
- ✅ **Extended unpacking** - `[first, *middle, last] = sequence` patterns (PEP 3132)
- ✅ **Property decorators** - Full support for `@property`, `@staticmethod`, `@classmethod` with setters/deleters
- ✅ **Async enhancements** - Fixed async comprehensions, async context managers, async generators with while/await
- ✅ **Python exception handling** - Catch native Python exceptions (e.g., `except asyncio.TimeoutError as e:`)
- ✅ **Dotted exception types** - Full support for `except module.ExceptionClass:` syntax

**Architecture Improvements:**
- 🔧 **Simplified scoping** - if/while/try/except/match/with blocks no longer create separate scopes (matches Python semantics)
- 🔧 **Proper walrus scoping** - Assignment expressions create variables in function scope, not block scope
- 🔧 **Binary expressions in async** - `and`/`or` operators properly handled in async comprehension conditions
- 🔧 **While loops in async generators** - Full async support for while loops containing await expressionsLanguage</h1>

<p><b>Modern, Python‑inspired language with a practical toolchain (interpreter, REPL, linter with auto‑fixes, formatter, optimizer) and a roadmap toward Python‑level sophistication.</b></p>

<p>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square" />
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green?style=flat-square" />
  <img alt="OS" src="https://img.shields.io/badge/OS-Windows%20%7C%20Linux-blueviolet?style=flat-square" />
</p>

<p>
  <span title="Interpreter">⚙️</span>&nbsp;Interpreter&nbsp;&nbsp;
  <span title="REPL">💬</span>&nbsp;REPL&nbsp;&nbsp;
  <span title="Formatter">🧹</span>&nbsp;Formatter&nbsp;&nbsp;
  <span title="Linter">🔍</span>&nbsp;Linter&nbsp;&nbsp;
  <span title="Optimizer">⚡</span>&nbsp;Optimizer
</p>

</div>

<p>
  <a href="#installation">📦 Install</a> •
  <a href="#quick-start">🚀 Quick start</a> •
  <a href="#linter-overview">🔍 Linter</a> •
  <a href="#documentation">📚 Docs</a> •
  <a href="#roadmap-high-level">🗺️ Roadmap</a>
  • <a href="#experimental-vm">🧪 VM (experimental)</a>
</p>

---


## ✨ Features at a glance

- 🧭 Clean, indentation‑based syntax (if/elif/else, while, for‑in)
- 💬 **Enhanced REPL**: Multi-line editing, persistent history, tab completion, REPL commands (`:help`, `:vars`, `:functions`)
- 📁 **Standard Library** (Python FFI + Pure EL): 
  - **Python FFI modules**: fs, http, datetime, regex, math (rapid development)
  - **Pure EL modules**: 17 modules, 204 functions — 100% Python-independent
    - regex, heap, deque, counter, csv, text_extra, pure_json, yaml, toml
    - tree, graph, bloom_filter, sorting, searching, pure_itertools, functools, statistics
  - **Opt-in overlay**: Set `EL_PURE_STDLIB=1` to use pure EL implementations
  - **Per-module control**: `EL_PURE_STD_<MODULE>=1` (e.g., `EL_PURE_STD_MATH=1`)
  - **See**: `docs/pure-stdlib-complete-summary.md` for complete documentation
- 🧩 Rich data model: lists, dicts, tuples, sets; slicing and destructuring with extended unpacking `[*first, last]`
- 🧪 Functions: defaults (evaluated at call time), keyword args, *varargs, **kwargs; call‑site * / ** unpacking; positional-only params (PEP 570)
- 🏷️ Classes and objects: single inheritance, implicit self, __init__, attribute access, super(), @property/@staticmethod/@classmethod decorators
- 🧯 Exceptions: try/except[/else][/finally], typed exceptions, raise/re‑raise, dotted exception types, Python exception compatibility
- 🔄 Generators: synchronous generators (yield) and generator expressions ((expr for x in iter))
- ⚡ Async/await: async functions, async generators, async comprehensions, async context managers, async for/while
- 🎯 Walrus operator: assignment expressions (`:=`) with proper function-scope semantics (PEP 572)
- 🧰 Pattern matching: match/case with literals, tuples, dicts, OR‑patterns, tuple rest, and basic class patterns
- 🔌 Imports: dotted and relative, packages with __init__.el, star‑import, configurable search path (EL_PATH, -I)
- 🔧 Tooling: formatter (whitespace normalization), rule‑rich linter with auto‑fixes, and an optional optimizer

## 📚 Documentation

**Core Documentation:**
- **[docs/README.md](docs/README.md)** - User guide and tutorials
- **[docs/language.md](docs/language.md)** - Complete language specification
- **[docs/api/interpreter-api.md](docs/api/interpreter-api.md)** - Interpreter API reference
- **[docs/api/builtins-api.md](docs/api/builtins-api.md)** - Built-in functions reference

## 🚀 Installation

```powershell
pip install -e .
```

- Requires Python 3.9+
- Installs the `el` command

## 🧑‍💻 Quick start

```powershell
# Enhanced REPL (with multi-line editing, history, tab completion)
el

# In the REPL:
el> def greet(name):
...     return f"Hello, {name}!"
... 
el> greet("World")
'Hello, World!'

# REPL commands:
el> :help         # Show available commands
el> :vars         # List all variables
el> :functions    # List all functions
el> :history      # Show command history
el> :clear        # Clear screen
el> :exit         # Exit REPL

# Force basic REPL (no prompt_toolkit features)
set EL_BASIC_REPL=1
el

# Run a file
el run examples\hello.el

# Format files
el fmt --write examples\*.el

# Lint and summarize
el lint --summary src

# Show version
el --version

# Machine-readable version/config
el --version-json
el --print-config
el --print-config-effective   # resolved settings after precedence (env > CLI > config)

# Contextual help
el help run   # or: el run --help
el help lint  # or: el lint --help
el help fmt   # or: el fmt --help
el help cache # or: el cache --help

# Debugger (MVP+): breakpoints, stepping, conditional BP, print, watches
el run --debug --break examples\hello.el:2 examples\hello.el
el run --debug --break :2 --debug-commands "n; n; c" examples\hello.el  # non-interactive scriptable session
# Load scripted debugger commands from a file (semicolon/comma separated)
el run --debug --debug-commands-file scripts\session.cmds --debug-commands "c" examples\loop.el
# Add a conditional breakpoint and print a value once, then continue
el run --debug --debug-commands "b :10?i>3; p i; c" examples\loop.el

# VM debugger: interactive text mode and JSON events. Supports step/next/continue, dynamic 'b' adds, bd/bc, and evaluated watches/conditions.
el run --engine vm --debug --break :2 --debug-commands "n; bl; c" examples\loop.el           # interactive text mode
el run --engine vm --debug --break :2 --debug-json --debug-commands "c" examples\loop.el       # JSON mode
el run --engine vm --debug --break :10 --debug-json --debug-json-verbose --debug-commands "b :12?i>3; c" examples\hello.el

# Tips
# - Add --debug-json-names with --debug-json-verbose to include named locals/upvalues (VM only)
# - See docs/debugger-json.md for examples and schema notes; docs/debugger.md for a quick command reference.
# - Non-interactive: Prefer --debug-json with --debug-commands (or --debug-commands-file). Set --debug-json-paths posix or
#   EL_DEBUG_JSON_PATHS=posix for stable paths across OS. VM text-mode defaults to continue (no prompt) when stdin/stderr aren’t TTY.
# - Optional: In JSON mode, you can add --debug-commands-wait (VM) to read a line of commands from stdin at each pause when TTYs, for ad-hoc control.

# Profiler (interpreter hot spots via cProfile)
python scripts/run_profiler.py examples\hello.el --iterations 10

# Note on CLI strictness
# Subcommands are strict about their flags by default (e.g., `fmt` won't accept `lint`-only flags).
# Set EL_RELAXED_SUBCOMMANDS=1 if you need a temporary compatibility mode (downgrades to warnings).
```

Add additional module paths (alongside EL_PATH):

```powershell
el run -I extras\lib myprog.el
```

## 🔍 Linter overview

- Names: undefined, unused locals/imports, shadowing (incl. builtin shadowing)
- Control flow: constant conditions, unreachable branches/code, inconsistent returns, duplicate/covered match literals
- Calls: positional‑after‑keyword, duplicate/conflicting kwargs (incl. ** mappings), signature checks for functions and methods, unknown method on known class/instance
- Style/quality: redundant boolean comparison, unnecessary else, dead store, literal‑only expression statements, redundant pass, redundant parentheses

List and explain rules:

```powershell
el lint --list-rules
el lint --format=json --explain=L3009
```

Auto‑fixes (conservative) are available for common issues such as unused imports, redundant comparisons/parentheses, unnecessary else, dead stores, literal‑only expressions, boolean‑return simplifications, and double negation. See docs/README.md for examples and macros like <code>@empty-branches</code> and <code>@redundant-parens</code>.

Inspect suppression directives present in files:

```powershell
el lint --explain-suppressions src
el lint --format=json --explain-suppressions src > suppressions.json
el lint --format=json --explain-suppressions --effective-mode=code src  # control disable-next-effective mapping
```

### Suppressions (quick)

- Inline: add `# ellint: disable=CODE1[,CODE2...]` on the same line.
- Next line: place `# ellint: disable-next=CODE1[,CODE2...]` on the previous line.
- Whole file: `# ellint: file-disable=CODE1[,CODE2...]` near the top.

Semantics: disable-next applies to the next code-bearing line (intervening comment-only and blank lines are skipped). You can restore legacy behavior by setting this in `el.toml`:

```toml
[lint]
disable_next_mode = "physical"  # or "code" (default)
```

For details, examples, and precedence, see `docs/README.md`.
The explainer also emits a `disable_next_effective` map in JSON (and a matching section in text mode) so you can see which line actually gets suppressed; use `--effective-mode=code|physical` to switch behavior per run.

For integrators, JSON schemas for CLI outputs live under `docs/schemas/`.
See also `docs/json-fields.md` for a concise field guide to these JSON outputs.
Examples of outputs live under `docs/examples/` and can be validated against schemas.

## ⚡ Optional optimizer

Enable conservative constant folding and helpers for strings, collections, range, math, and more—guarded by strict size limits and feature toggles in <code>el.toml</code>.

```powershell
el run --opt path\to\program.el
```

## 📚 Documentation

- User guide: docs/README.md
- Language specification: docs/language.md
- Linter rule reference: docs/rules.md
 - Tracing the VM and tools (grep/cat/tail, rotation, gzip, time filters): docs/trace.md
 - Trace predicate cookbook: docs/trace_predicates.md
 - RFCs: docs/rfcs/
 - Pure stdlib overlay (opt-in): docs/pure-stdlib.md

Examples
- Top-level `examples/` are `.el` programs only.
- Historical Python demo scripts have been archived under `docs/examples/python/` for reference.
 - Pure stdlib overlay (Phase 2): Set `EL_PURE_STDLIB=1` to prefer `el/pure_stdlib/` modules when present.
  - Per-module: `EL_PURE_STD_<MODULE>=1` (e.g., `EL_PURE_STD_MATH=1`, `EL_PURE_STD_FS=1`).
  - Examples: `examples/pure_math_demo.el`, `examples/pure_fs_demo.el`, `examples/pure_datetime_demo.el`, `examples/pure_text_demo.el`, `examples/pure_regex_demo.el`, `examples/pure_overlay_showcase.el`.
    - Recent additions: math median_low/median_high; fs splitdrive/with_suffix/with_stem; datetime date_diff_ymd and ISO week start/end; text partition/rpartition.

## 🧪 Experimental VM

Status: Experimental — the VM/IR exists today for exploration and performance work; the interpreter remains the default and most complete runtime.

What you get
- A stack‑based VM and IR compiler that covers a growing subset of EL
- Tooling: IR disassembly (`--disasm`, add `--disasm-consts`), execution tracing (`--trace`, `--trace-json`, with rotation/gzip/output options), and a simple opcode profiler (`--profile-vm`, export options available)
- Debugger: interactive text mode and non‑interactive JSON mode. Supports breakpoints (with optional conditions evaluated at pause time), step/next/continue, stack listing, source excerpts, print (p <expr>), watches (w/wl/wd/wc), and dynamic breakpoint management (b/bl/bd/bc). JSON pause events to stderr (`--debug-json[‑verbose]`) include `engine` and `schema_version` metadata; conditional evaluation failures are reported via `condition_error` and watch `error` fields.

Notes
- In non-interactive environments where stdin/stderr are not TTYs, the VM’s text-mode debugger avoids prompting and defaults to
  `continue` so automated runs don’t hang. Use `--debug-commands` to drive execution explicitly when needed.

Try it

```powershell
el run --engine vm examples\arith.el
el run --engine vm --disasm examples\arith.el                 # show IR before executing
el run --engine vm --trace --trace-json --trace-out trace.jsonl examples\arith.el
el run --engine vm --profile-vm --profile-vm-export chrome --profile-vm-export-out trace.chrome.json
```

Learn more: see `docs/trace.md` (tracing & tools) and `docs/rfcs/0001-ir-and-vm.md` (design notes).

## 🧩 Language Server (experimental)

Phase 0 provides a minimal LSP server that syncs documents and publishes linter diagnostics over stdio. It also offers hover info (diagnostic and symbol), quick fixes (including a fix‑all), navigation (including cross‑file and class‑method jumps), smart completions, workspace symbol search, and **background workspace indexing** for improved performance.

- Start as a module:

```powershell
python -m el.lsp_server
```

- **Capabilities**:
  - **Diagnostics & Fixes**: Full-sync (`didOpen`/`didChange`/`didSave`), `textDocument/publishDiagnostics` from the EL linter, `textDocument/codeAction` quick fixes
  - **Navigation**: `textDocument/definition` for local defs/imports with cross-file resolution, multi-hop module alias chains; `textDocument/references` with **scope-awareness and cross-file support** (local variables scoped to functions, global symbols searched across workspace), `textDocument/documentHighlight`; **`textDocument/prepareCallHierarchy`** and **call hierarchy** (incoming/outgoing calls) for analyzing function call relationships — ✅ Completed
  - **Refactoring**: `textDocument/rename` with **scope-aware cross-file support** (renames local variables within scope, global symbols across workspace), `textDocument/prepareRename` for validation
  - **Symbols**: `textDocument/documentSymbol` (flat list), `workspace/symbol` across open docs and workspace roots with **fast index-based lookup**
  - **Editing Assistance**: `textDocument/completion` with **intelligent ranking** (locals > functions/classes > imports > builtins), attribute completions, keyword-argument suggestions; `textDocument/signatureHelp` with active parameter tracking; `textDocument/foldingRange` for **code folding** (functions, classes, blocks, imports); **`textDocument/semanticTokens/full`** for **semantic syntax highlighting** (23 token types including variables, functions, classes, parameters, keywords, with 10 modifiers for declaration, definition, readonly, etc.) — ✅ Completed
  - **Hover Information**: `textDocument/hover` showing rule details, symbol signatures, and type information
  - **Performance**: **Background workspace indexing** automatically indexes all `.el` files in workspace roots (up to 1000 files), with incremental updates on file save and file system changes. Index-based lookups provide fast symbol search, cross-file references, and **call hierarchy analysis**. **Persistent index caching** stores the workspace index to disk (JSON; optional SQLite with `EL_LSP_SQLITE_CACHE=1`), providing 5-15x faster server restarts (instant index availability instead of 5-30 second reindexing). — ✅ Completed
- No external dependencies. Set `EL_LSP_DEBUG=1` to print basic server logs to stderr.
- Editor integration: configure your client to launch `python -m el.lsp_server` and communicate over stdio.

The server captures workspace roots during initialize (`rootUri`/`workspaceFolders`) and immediately starts a background thread to index all `.el` files. The index is automatically updated when files are saved (`textDocument/didSave`) or changed on disk (`workspace/didChangeWatchedFiles`). For workspace symbol search and cross-file references, the server uses the pre-built index when available for fast lookups, with automatic fallback to on-demand scanning if the index is not ready. Persistent cache is loaded on startup when available. Tune with `EL_LSP_WS_SYMBOL_MAX` or via settings:

```jsonc
// Workspace settings example
{
  "el": {
    "workspaceSymbolMax": 300,
    "enableWorkspaceScan": true,
    "rules": { "L3001": true }
  }
}
```

Cross‑file navigation currently resolves:
- `from pkg.mod import Foo` → go to definition jumps into `pkg.mod` at `Foo`.
- `import pkg.mod as m` → go to definition jumps to start of `pkg.mod`.
- `m.Foo` where `m` is an import alias → go to definition resolves `Foo` in `pkg.mod`.
- `C.m` where `C` is imported via `from pkg.mod import C` → go to definition resolves `m` within class `C` in `pkg.mod` (falls back to `C` if method isn't found).
- `C.m` where `C` is defined locally in the same file → jumps to the method definition inside `C`.

The background indexing system provides significant performance improvements for large workspaces by eliminating the need to walk the filesystem for every symbol search or cross-file reference lookup.

Future phases will extend attribute resolution depth, broaden completions, and add type inference capabilities.

## 🗺️ Roadmap (high‑level)

Status keys: [x] done, [~] partial/in progress, [ ] planned

Milestone 1 — Runtime and performance
- [x] Bytecode/IR VM with a simple stack machine (see docs/rfcs/0001-ir-and-vm.md)
- [x] AST import cache (on-disk) and invalidation
- [x] Compiled bytecode caches for VM
- [~] Optimizer passes (constant folding, peepholes) migrated to IR; inliner for small functions (peepholes/identities exist; inliner TBD)
- [x] Basic profiler hooks; timing and flamegraph sampling (opcode profiler + exports to Speedscope/Chrome)

Milestone 2 — Ecosystem and tooling depth
- [x] Debugger hooks (breakpoints/step/stack), code excerpts and improved tracebacks
  - Interpreter debugger: breakpoints (incl. conditional with ?COND), step/next/continue, stack listing, source excerpts, print (p <expr>), watches (w/wl/wd/wc), dynamic breakpoint management (b/bl/bd/bc), JSON pause events (`--debug-json`, `--debug-json-verbose`).
  - VM debugger: supports interactive text mode and non‑interactive JSON mode. Breakpoints (with preserved/evaluated conditions), step/next, JSON pause events (basic/verbose), dynamic `b` adds, `bd`/`bc`, evaluated watches, and `bl` listing are available. Conditional breakpoint expressions are evaluated at pause time; failures are reported via `condition_error`.
  - VM debugger JSON enrichment: add `--debug-json-names` with `--debug-json-verbose` to emit named locals and upvalues in verbose pause events.
   - [x] Debugger JSON path normalization: stable `file` fields across OSes via `--debug-json-paths posix` (or `EL_DEBUG_JSON_PATHS=posix`); applies to interpreter and VM
- [x] Language Server Protocol (LSP) for editor features — **PRODUCTION READY**
  - [x] Phase 0: Diagnostics, hover, code actions, document sync
  - [x] Navigation: Go to definition, find references, document/workspace symbols, call hierarchy, document highlights
  - [x] Editing: Smart completions with ranking, signature help, code folding, semantic tokens (syntax highlighting with range support - 76x faster)
  - [x] Refactoring: Scope-aware rename with cross-file support
  - [x] Performance: Background workspace indexing (1000 files), persistent disk cache with gzip compression (68% smaller) and SQLite backend (4x faster updates), progress notifications ($/progress), cache management commands (el.cacheStats, el.clearCache, el.rebuildIndex)
  - [ ] Type story: Optional annotations + static checks (requires language design work)
- [ ] Type story (optional annotations + static checks) and hints in tooling
- [x] Packaging: build/publish workflow, module bundling, dependency metadata (packaging via pyproject + console scripts; bundling TBD)
 - [x] Trace tooling suite: `el-trace-grep`/`el-trace-cat`/`el-trace-tail`/`el-trace-stats` with rotation, gzip, time filters, pretty stats, tagging, and `el.toml` defaults
 - [x] VM JSON tracing: `--trace-json-lite` mode to reduce trace size by omitting heavy fields in verbose traces
 - [x] Debugger JSON enrichment (VM): optional named locals/upvalues via `--debug-json-names`
 - [x] Trace analytics and schemas: grep/stats percent and sum-percent, sort-by for aggregated outputs, provenance metadata (generated_by), wrapper with totals via `--stats-tag` or `--wrap`, and published JSON Schemas for grep/stats/tail/VM outputs

Milestone 3 — Language and interop
- [x] Async I/O model: async/await fully implemented — **PRODUCTION READY**
  - [x] Syntax: async def, await expressions, async for, async with
  - [x] Execution: Nested awaits, proper async context tracking
  - [x] Exception handling: Full try/except/else/finally support in async context
  - [x] Concurrency: gather() builtin for running multiple coroutines
  - [x] Testing: 21 comprehensive async tests, all passing
  - [~] Async stdlib: HTTP client, WebSockets, file I/O, timers
  - HTTP client: ahttp (async wrappers over http) — non-blocking via thread offloading
  - File I/O: afs (async wrappers over fs) — non-blocking via thread offloading
  - Timers: timers.sleep/set_timeout/set_interval/clear_timer — asyncio-based
  - WebSockets: optional via `el/stdlib/websockets.py` (requires `pip install websockets`); zero-deps default remains
- [x] FFI/interop with Python for gradual ecosystem access (py_import, py_type, py_isinstance, py_dir builtins; full Python library access via el/ffi.py module)
- [x] Decorators: Full decorator support for functions and classes (@decorator syntax) — **PRODUCTION READY**
- [x] Generators: Full synchronous generator support (yield) and generator expressions ((expr for x in iter)) — **PRODUCTION READY**
  - [x] Syntax: yield statements in functions, generator expression syntax
  - [x] Execution: Proper generator state management, lazy evaluation
  - [x] Testing: 37 comprehensive tests (17 generators + 20 generator expressions), all passing
  - [x] Async generators: async def with yield
    - Limitations: yields are collected upfront (no truly streaming or infinite async generators yet); running multiple async generators concurrently (e.g., via gather) is not supported; these will be addressed in a later streaming implementation.
- [~] Richer pattern matching (class patterns, guards) — initial class patterns and guards exist

Milestone 4 — Standard library growth (Two-Phase Strategy)
- [~] **Phase 1 - Python FFI Scaffolding** (Current - Rapid Development):
  - [x] Core modules: asyncio, json, time, math, random, os, sys, collections, functools (9 modules)
  - [x] fs module: 25+ file operations (read, write, glob, walk, etc.) — **63 tests passing**
  - [x] http module: Complete HTTP client with sessions — **55 tests passing**
  - [x] datetime module: 38 date/time functions with timezone support — **63 tests passing**
  - [x] regex module: 19+ regex functions (match, search, sub, compile, flags) — **49 tests passing**
  - [x] math module: Extended mathematical operations and statistics — **10 tests passing**
  - [x] **Phase 2 - Pure EL Native Modules** (91% complete - 204 functions implemented):
  - [x] **Completed Modules** (17 modules, 204 functions):
    - **Stage 1: Regular Expressions** (9 functions)
      - regex: NFA-based pattern matching engine — **100% Python-independent**
        - Patterns: ., *, +, ?, ^, $, character classes [abc], ranges [a-z], negation [^abc]
        - Functions: compile, rematch, fullmatch, search, findall, split, sub, subn, escape
        - Flags: IGNORECASE, MULTILINE, DOTALL, VERBOSE, ASCII, LOCALE
    - **Stage 3: Data Structures** (34 functions)
      - heap: Min/max heap with heapsort, nsmallest/nlargest (15 functions)
      - deque: Double-ended queue with O(1) operations (10 functions)
      - counter: Frequency counting and multiset operations (9 functions)
    - **Stage 4: Utilities** (28 functions)
      - csv: Full CSV parser/writer with dialects (14 functions)
      - text_extra: Advanced text utilities (14 functions)
    - **Stage 6: Data Formats** (26 functions)
      - pure_json: JSON parser/encoder (7 functions)
      - yaml: YAML parser (12 functions)
      - toml: TOML parser (7 functions)
    - **Stage 7: Advanced Data Structures** (45 functions)
      - tree: Binary tree, BST, AVL tree (19 functions)
      - graph: Graph algorithms (DFS, BFS, dijkstra, etc.) (18 functions)
      - bloom_filter: Probabilistic set membership (8 functions)
    - **Stage 8: Algorithms** (19 functions)
      - sorting: 11 sorting algorithms (quicksort, mergesort, timsort, etc.)
      - searching: 8 search algorithms (binary, interpolation, jump, etc.)
    - **Stage 9: Collections** (22 functions)
      - pure_itertools: Iterator utilities (14 functions) — renamed from collections.el to avoid Python stdlib collision
      - functools: Functional programming utilities (8 functions)
    - **Stage 10: Statistics** (18 functions)
      - statistics: Comprehensive statistical analysis (mean, median, mode, variance, stdev, correlation, linear_regression, etc.)
    - **Core Pure Modules** (previously delivered):
      - math: Complete math library with 49 functions — **100% Python-independent**
        - Constants: PI, E, TAU
        - Basic: gcd, lcm, clamp, isclose, fsum, mean, sign, clamp01, lerp, map_range, ipow
        - Statistics: median, median_low, median_high, mode, variance, stdev
        - Combinatorics: factorial, perm, comb
        - Trigonometry: sin, cos, tan, asin, acos, atan, atan2, degrees, radians (Taylor series)
        - Exponential/Log: exp, log, log10, log2, sqrt, pow (Newton-Raphson)
        - Hyperbolic: sinh, cosh, tanh
        - Rounding: ceil, floor, trunc, round_even, fabs, copysign, fmod, modf
      - fs: path ops including join/normalize/relpath/common{path,prefix}, splitdrive, with_suffix, with_stem (17 functions) — **100% Python-independent** (uses os_sep() builtin)
      - datetime: deterministic helpers + ISO week, date_add_ymd/date_diff_ymd, iso_week_start/end (19 functions) — **100% Python-independent**
      - text: utilities including split/find/count/title and partition/rpartition (18 functions) — **100% Python-independent**
  - [x] **Documentation**: Complete reference documentation for all 204 functions (docs/pure-stdlib-complete-summary.md)
  - [x] **Testing**: All 1046 tests passing, including 14 pure_itertools tests
  - [ ] **Remaining Stages** (blocked by language features - see docs/pure-stdlib-remaining-stages.md):
    - Stage 5: Platform Extensions (subprocess, http) — requires FFI/OS APIs
    - Stage 11: Cryptography (hash, AES, RSA) — requires ord()/chr() builtins, bitwise operators
    - Stage 12: Compression (huffman, lzw) — requires bitwise operators, bytes type
    - Stage 13: Encoding (base64, URL encoding) — requires ord()/chr() builtins
    - Stage 14: Binary Protocols (struct, msgpack) — requires bytes type
  - [x] **Builtins added**: 
    - os_sep() for OS-agnostic path separator access
    - file_exists(), file_size(), is_file(), is_dir(), list_dir(), mkdir(), remove_file() for file I/O
  - [x] **Bug fixes**: Module naming collision with Python stdlib (collections.el → pure_itertools.el)
  - [ ] **Goal**: Complete pure EL implementation after language enhancements (ord/chr, bytes type, bitwise operators)

Design principles
- Simplicity first: fewer foot‑guns; predictable behavior
- Conservative transformations: formatter/linter/fixers avoid risky rewrites
- Observability: JSON outputs with schemas; CLI flags and docs for automation

## 📄 License

MIT

## 🧹 Cache maintenance

The import and bytecode caches live under `__elcache__/` next to your sources. Use the `cache` command to inspect or clean them.

- Show cache status (locations and sizes):

```powershell
el cache --cache-status src tests
```

- Prune only stale entries (older EL/Python versions):

```powershell
el cache --cache-prune src
```

- Dry-run cleaning to preview deletions:

```powershell
el cache --cache-dry-run src
```

Tips
- Add `--format=json` for machine-readable output. In prune mode, JSON includes `pruned_files`, `pruned_details`, and `pruned_by` entries.
- Use `--cache-exts elc,elbc` to limit which cache file types are targeted (default is both).

## 🧰 Developing locally

Requirements

- Python 3.9+
- Windows or Linux (PowerShell examples below)

Setup and tests

```powershell
# Create and activate a virtual environment (PowerShell)
python -m venv .venv
. .\.venv\Scripts\Activate.ps1

# Install the package in editable mode
pip install -e .

# (Optional) Install dev/test deps (pytest, jsonschema)
pip install -r requirements.txt

# Run the test suite
pytest -q
```

Notes

- jsonschema is optional; schema validation tests will be skipped if it isn’t installed.
- This project intentionally avoids CI; please run tests locally before committing.
- Console scripts are installed as entry points: `el`, `el-trace-grep`, `el-trace-cat`, `el-trace-tail`, `el-trace-stats`.
- Windows PowerShell is fully supported; examples use backslashes for paths.
- Debugger JSON: `--debug-json` emits pause events to stderr; add `--debug-json-verbose` to include frames and locals. Use `--debug-json-out file.jsonl` to tee events to a file. Add `--debug-json-paths posix` to normalize file paths in JSON (or set `EL_DEBUG_JSON_PATHS=posix`). See `docs/debugger-json.md`.

## 🚢 Releasing (manual)

This project intentionally avoids CI/CD. To cut a release:

1) Version bump

- Update `pyproject.toml` `[project].version`.
- Ensure the fallback string in `el/cli.py` (used when package metadata is unavailable) reflects the new version if needed.
- Update `CHANGELOG.md` with highlights.

2) Sanity checks

- Run the full test suite: `pytest -q`.
- Skim docs for accuracy (notably `docs/trace.md`, `docs/debugger-json.md`, and schema references under `docs/schemas/`).

3) Build and verify artifacts

```powershell
# Install build tooling
python -m pip install --upgrade build twine

# Build sdist and wheel
python -m build

# Verify metadata
twine check dist/*
```

4) Publish to PyPI (maintainers)

```powershell
twine upload dist/*
```

5) Tag the release in git

```powershell
git tag v<NEW_VERSION>
git push --tags
```

Post-release

- Verify `pip install el-lang` installs and `el --version` matches.
- Optionally update README badges or docs links if anything changed.

