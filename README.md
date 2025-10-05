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

> Project state: EL has grown beyond a teaching toy. It’s a maturing language with real tooling and ~495 tests. While not yet at Python’s breadth or performance, its goal is to approach Python‑level ergonomics with a simpler surface and conservative semantics. APIs may evolve before 1.0.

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

## 🗺️ Roadmap (high‑level)

Status keys: [x] done, [~] partial/in progress, [ ] planned

Milestone 1 — Runtime and performance
- [x] Bytecode/IR VM with a simple stack machine (see docs/rfcs/0001-ir-and-vm.md)
- [x] AST import cache (on-disk) and invalidation
- [x] Compiled bytecode caches for VM
- [~] Optimizer passes (constant folding, peepholes) migrated to IR; inliner for small functions (peepholes/identities exist; inliner TBD)
- [x] Basic profiler hooks; timing and flamegraph sampling (opcode profiler + exports to Speedscope/Chrome)

Milestone 2 — Ecosystem and tooling depth
- [ ] Debugger hooks (breakpoints/step/stack), code excerpts and improved tracebacks
- [ ] Language Server Protocol (LSP) for editor features (hover, go‑to, diagnostics)
- [ ] Type story (optional annotations + static checks) and hints in tooling
- [~] Packaging: build/publish workflow, module bundling, dependency metadata (packaging via pyproject + console scripts; bundling TBD)
 - [x] Trace tooling suite: `el-trace-grep`/`el-trace-cat`/`el-trace-tail`/`el-trace-stats` with rotation, gzip, time filters, pretty stats, tagging, and `el.toml` defaults
 - [x] VM JSON tracing: `--trace-json-lite` mode to reduce trace size by omitting heavy fields in verbose traces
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

## 🧪 Experimental VM

An initial Intermediate Representation (IR) and stack‑based Virtual Machine (VM) are available for experiments and future performance work. A growing subset of EL compiles to this IR today:

- Expressions: literals, variables, arithmetic (+, -, *, /, %, //, **), comparisons (<, <=, >, >=, ==, !=), unary -, not
- Collections: list/tuple/dict/set literals; indexing a[i] and slicing a[i:j:k]
- Membership: in / not in
- Control flow: if/elif/else, while with break/continue, for‑in loops (via iterators, e.g. range)
- Functions: definition and calls including positional, keyword args, and call‑site *args/**kwargs; vararg/kwvar capture in function headers; default arguments evaluated at call time; basic closures (capturing outer locals) supported
- Return statements
- Exceptions and with: try/except[/else][/finally], typed except matching, re‑raise; with‑statements call __enter__/__exit__ with Python‑like semantics
- Minimal builtins available in VM mode: len, print, range
 - Developer tooling: IR disassembler via `--disasm` (add `--disasm-consts` to include constants); simple execution tracing via `--trace`
  - Profiling: minimal opcode frequency profiler via `--profile-vm` (use `--profile-vm-json` for JSON output); export to Speedscope or Chrome trace via `--profile-vm-export`
  - Tracing extras: sampling with `--trace-every` and `--trace-every-ms`, label hints with `--trace-labels`, source locations with `--trace-src`, JSON traces with `--trace-json` (use `--trace-json-lite` to omit heavy fields), file output via `--trace-out`, optional gzip with `--trace-gzip`, size-based rotation via `--trace-max-bytes`/`--trace-rotate-keep`, and time-based rotation via `--trace-rotate-interval`
  - Post-run tooling: `el-trace-grep`, `el-trace-cat`, `el-trace-tail`, `el-trace-stats` for filtering, concatenation, live tailing, and quick summaries of JSONL traces (rotation/gzip aware), with time filters `--min-ts-ns` and `--since DUR`. Tail supports `--quiet` (stats only) and `--stats-pretty` (TTY-friendly snapshots).

Try it on supported snippets:

```powershell
el run --engine vm examples\arith.el
el run --engine vm --disasm examples\arith.el          # print IR before executing
el run --engine vm --disasm --disasm-consts examples\arith.el  # include constants table in disassembly
el run --engine vm --disasm --disasm-color examples\arith.el   # colorize disassembly (ANSI)
# Note: when neither --disasm-color nor --disasm-no-color are set, color is auto-enabled on TTYs
# Configure disassembler output via el.toml (can be overridden by CLI):
#   [disasm]\n#   legend = true        # append a label legend at the end
#   repr_limit = 120     # truncate large constant reprs to N chars (omit to disable)
el run --engine vm --disasm --disasm-legend --disasm-repr-limit=120 examples\arith.el  # CLI overrides
el run --engine vm --disasm --disasm-loc=hide examples\arith.el   # hide @loc in disassembly
el run --engine vm --trace examples\arith.el           # show a minimal VM trace while running
el run --engine vm --trace --trace-verbose examples\arith.el  # include a stack snapshot per step
el run --engine vm --trace --trace-verbose --trace-locals examples\arith.el  # include locals snapshot per step
el run --engine vm --trace --trace-verbose --trace-upvalues examples\arith.el  # include upvalues snapshot per step (if available)
el run --engine vm --trace --trace-src examples\arith.el  # append source locations to trace lines when available
el run --engine vm --trace --trace-json --trace-out=trace.jsonl examples\arith.el  # write JSONL traces to a file
el run --engine vm --trace --trace-json --trace-out=trace.jsonl.gz --trace-gzip examples\arith.el  # gzip JSONL
el run --engine vm --trace --trace-json --trace-out=trace.jsonl --trace-max-bytes 10485760 --trace-rotate-keep 5 examples\arith.el  # rotate by size
el run --engine vm --trace --trace-json --trace-out=trace.jsonl --trace-rotate-interval hour examples\arith.el  # rotate hourly
el run --engine vm --ir-opt examples\arith.el          # run simple peephole optimizer before executing
el run --engine vm --profile-vm examples\arith.el      # print opcode execution counts at exit
el run --engine vm --profile-vm --profile-vm-json examples\arith.el  # JSON output
el run --engine vm --profile-vm --profile-vm-export speedscope --profile-vm-export-out profile.speedscope.json  # export profile
el run --engine vm --profile-vm --profile-vm-export chrome --profile-vm-export-out trace.chrome.json  # export Chrome trace

Notes
- The VM path is opt‑in via --engine vm. Interpreter remains the default and feature‑complete.
- This is evolving; expect opcode set and compiler coverage to expand. See docs/rfcs/0001-ir-and-vm.md for design details.
- Closures capture outer locals by reference via upvalue cells. Nonlocal assignment is supported (writeable upvalues), including transitive captures.

Example (VM mode) — writeable upvalues:

```el
def outer():
  x = 0
  def inc():
    x = x + 1   # nonlocal write
  inc(); inc()
  return x
return outer()
```

Configure IR optimization in `el.toml`:

```toml
[opt]
ir = true   # run peephole optimizer in VM mode by default
```

This flag is experimental and will expand over time as the IR compiler grows to cover more of the language. See docs/rfcs/0001-ir-and-vm.md for design details and the roadmap.

### Optimizer notes (VM mode)

The peephole optimizer is conservative and size-aware:

- Constant folding on adjacent constants for arithmetic and unary ops (with small-size guards for strings/collections)
- Identity folds like `x + 0 -> x`, `0 + x -> x`, `x * 1 -> x`, `1 * x -> x` when patterns are unambiguous
- Stack-shuffle cleanups: `DUP; POP`, `SWAP; SWAP`, and `ROT3; ROT3; ROT3` are removed
 - Numeric identities: `x * 0 -> 0`, `0 * x -> 0`, `x / 1 -> x`, `x // 1 -> x`, `x % 1 -> 0` under strict pattern guards
 - Pure-producer cleanup: any pure push immediately followed by `POP` is removed, including chains (e.g., `LOAD a; LOAD b; POP; POP`)
 - Unary fold on constants: `NOT True -> False`, `NOT 0 -> True`, etc., guarded for safety
 - Constant comparisons: `CONST a; CONST b; CMP(<, <=, >, >=, ==, !=)` fold to a boolean when both operands are constants

### Tracing tips

- Use `--trace` for a light per-op trace; add `--trace-verbose` to include a snapshot of the stack and try-depth.
- Add `--trace-locals` to include locals in the verbose snapshot.
- Add `--trace-upvalues` to include captured upvalues when available (functions/closures that define `upvalue_names`).
 - Add `--trace-upvalues-names` to render upvalues as `name=value` pairs when available.
 - Use `--profile-vm` to see which opcodes are hottest; add `--profile-vm-json` for machine-readable output.

JSON trace fields now include schema_version (currently 1), a per-run run_id, and ts_ns (monotonic nanoseconds since the trace session started) to help downstream tooling correlate and order events. See docs/trace_json.md for the full schema.

Enable it per run with `--ir-opt` or by default via `el.toml`:

```toml
[opt]
ir = true
 
[trace]
enable = false      # set true to enable --trace by default
verbose = false     # default for --trace-verbose
locals = false      # default for --trace-locals
upvalues = false    # default for --trace-upvalues
upvalues_names = false
repr_limit = 120    # default cap for verbose repr truncation
every = 0           # print every Nth instruction; omit or 0/None for every instruction
labels = false      # include label hints in trace
src = false         # include source location (line:col) if available
json = false        # when true, emit JSONL traces by default
json_lite = false   # when true, omit heavy fields (stack/locals/upvalues/try_depth) from verbose JSON traces
out = "trace.jsonl" # write traces to this file by default
gzip = false         # gzip-compress trace file when writing to a file
max_bytes = 0        # rotate after N bytes (0/None to disable)
rotate_keep = 5      # number of rotated files to keep

# Disassembler defaults (optional)
[disasm]
legend = false     # append a label legend
repr_limit = 120   # truncate constant repr()
loc = true         # show @loc; set false to hide
```

## 🧰 Developing locally

Requirements:

- Python 3.9+
- Windows or Linux (PowerShell examples below)

Setup and tests:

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
- No CI is used in this repo by design; please run tests locally before committing.
- Console scripts are installed as entry points: `el`, `el-trace-grep`, `el-trace-cat`, `el-trace-tail`, `el-trace-stats`.
- On Windows, PowerShell is fully supported; examples in docs use backslashes for paths.

## 🚢 Releasing (manual)

This project intentionally avoids CI/CD. To cut a release:

1) Version bump

- Update `pyproject.toml` `[project].version`.
- Ensure `el/cli.py` fallback string (used when package metadata is unavailable) reflects the new version if needed.
- Update `CHANGELOG.md` with the new version and highlights.

2) Sanity checks

- Run the full test suite: `pytest -q`.
- Skim docs for accuracy (notably `docs/trace.md`, `docs/json-fields.md`, and schema references under `docs/schemas/`).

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

- Verify `pip install el-lang` installs and the `el --version` matches.
- Optionally update README badges or docs links if anything changed.
