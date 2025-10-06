<div align="center">

<h1>EL — Easy Language</h1>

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

EL combines a compact, readable syntax with practical tooling to help you write clear, correct code. It supports functions, classes (single inheritance, implicit self, super()), exceptions, with‑statements, comprehensions, and pattern matching.

> Project state: EL has grown beyond a teaching toy. It’s a maturing language with real tooling and 500+ tests. While not yet at Python’s breadth or performance, its goal is to approach Python‑level ergonomics with a simpler surface and conservative semantics. APIs may evolve before 1.0.

## ✨ Features at a glance

- 🧭 Clean, indentation‑based syntax (if/elif/else, while, for‑in)
- 🧩 Rich data model: lists, dicts, tuples, sets; slicing and destructuring with a single rest pattern
- 🧪 Functions: defaults (evaluated at call time), keyword args, *varargs, **kwargs; call‑site * / ** unpacking
- 🏷️ Classes and objects: single inheritance, implicit self, __init__, attribute access, and super()
- 🧯 Exceptions: try/except[/else][/finally], typed exceptions, and raise/re‑raise
- 🧰 Pattern matching: match/case with literals, tuples, dicts, OR‑patterns, tuple rest, and basic class patterns
- 🔌 Imports: dotted and relative, packages with __init__.el, star‑import, configurable search path (EL_PATH, -I)
- 🔧 Tooling: formatter (whitespace normalization), rule‑rich linter with auto‑fixes, and an optional optimizer

Full documentation lives in <code>docs/README.md</code> (usage guide) and <code>docs/language.md</code> (language spec).

## 🚀 Installation

```powershell
pip install -e .
```

- Requires Python 3.9+
- Installs the `el` command

## 🧑‍💻 Quick start

```powershell
# REPL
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
  - **Navigation**: `textDocument/definition` for local defs/imports with cross-file resolution, multi-hop module alias chains; `textDocument/references` with **scope-awareness and cross-file support** (local variables scoped to functions, global symbols searched across workspace), `textDocument/documentHighlight`; **`textDocument/prepareCallHierarchy`** and **call hierarchy** (incoming/outgoing calls) for analyzing function call relationships
  - **Refactoring**: `textDocument/rename` with **scope-aware cross-file support** (renames local variables within scope, global symbols across workspace), `textDocument/prepareRename` for validation
  - **Symbols**: `textDocument/documentSymbol` (flat list), `workspace/symbol` across open docs and workspace roots with **fast index-based lookup**
  - **Editing Assistance**: `textDocument/completion` with **intelligent ranking** (locals > functions/classes > imports > builtins), attribute completions, keyword-argument suggestions; `textDocument/signatureHelp` with active parameter tracking; `textDocument/foldingRange` for **code folding** (functions, classes, blocks, imports); **`textDocument/semanticTokens/full`** for **semantic syntax highlighting** (23 token types including variables, functions, classes, parameters, keywords, with 10 modifiers for declaration, definition, readonly, etc.)
  - **Hover Information**: `textDocument/hover` showing rule details, symbol signatures, and type information
  - **Performance**: **Background workspace indexing** automatically indexes all `.el` files in workspace roots (up to 1000 files), with incremental updates on file save and file system changes. Index-based lookups provide fast symbol search, cross-file references, and **call hierarchy analysis**. **Persistent index caching** stores the workspace index to disk, providing 5-15x faster server restarts (instant index availability instead of 5-30 second reindexing).
- No external dependencies. Set `EL_LSP_DEBUG=1` to print basic server logs to stderr.
- Editor integration: configure your client to launch `python -m el.lsp_server` and communicate over stdio.

The server captures workspace roots during initialize (`rootUri`/`workspaceFolders`) and immediately starts a background thread to index all `.el` files. The index is automatically updated when files are saved (`textDocument/didSave`) or changed on disk (`workspace/didChangeWatchedFiles`). For workspace symbol search and cross-file references, the server uses the pre-built index when available for fast lookups, with automatic fallback to on-demand scanning if the index is not ready. Tune with `EL_LSP_WS_SYMBOL_MAX` or via settings:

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
  - [x] Editing: Smart completions with ranking, signature help, code folding, semantic tokens (syntax highlighting)
  - [x] Refactoring: Scope-aware rename with cross-file support
  - [x] Performance: Background workspace indexing (1000 files), persistent disk cache (5-15x faster restarts)
  - [ ] Type story: Optional annotations + static checks (requires language design work)
- [ ] Type story (optional annotations + static checks) and hints in tooling
- [x] Packaging: build/publish workflow, module bundling, dependency metadata (packaging via pyproject + console scripts; bundling TBD)
 - [x] Trace tooling suite: `el-trace-grep`/`el-trace-cat`/`el-trace-tail`/`el-trace-stats` with rotation, gzip, time filters, pretty stats, tagging, and `el.toml` defaults
 - [x] VM JSON tracing: `--trace-json-lite` mode to reduce trace size by omitting heavy fields in verbose traces
 - [x] Debugger JSON enrichment (VM): optional named locals/upvalues via `--debug-json-names`
 - [x] Trace analytics and schemas: grep/stats percent and sum-percent, sort-by for aggregated outputs, provenance metadata (generated_by), wrapper with totals via `--stats-tag` or `--wrap`, and published JSON Schemas for grep/stats/tail/VM outputs

Milestone 3 — Language and interop
- [ ] Async I/O model and/or threads; timers and basic networking APIs
- [ ] FFI/interop with Python for gradual ecosystem access
- [~] Richer pattern matching (class patterns, guards), iterators/generators (initial class patterns and guards exist; generators TBD)

Milestone 4 — Standard library growth
- [~] Filesystem, subprocess, JSON, basic time; YAML/http/datetime-tz/random/hashing TBD
- [ ] Data structures (deque, heap, OrderedMap), text utilities, math/stats helpers

Design principles
- Simplicity first: fewer foot‑guns; predictable behavior
- Conservative transformations: formatter/linter/fixers avoid risky rewrites
- Observability: JSON outputs with schemas; CLI flags and docs for automation

<!-- Contributing section removed per project policy: this is a personal project. -->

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

