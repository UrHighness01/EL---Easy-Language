# EL (Easy Language)

EL is a modern, Python‑inspired language with a practical toolchain (interpreter, REPL, formatter, linter with auto‑fixes, small optimizer) and a roadmap toward Python‑level sophistication, while retaining a simpler, predictable surface.

Status
- Maturing project, beyond teaching-only scope.
- Actively developed: v0.2.0.dev0 with 500+ tests across lexer/parser/interpreter/VM/tools/CLI.
- Pre‑1.0: semantics and APIs may still evolve; runtime and stdlib breadth are growing.

Highlights (0.2.0.dev0):
- Significant indentation (Python-like) with a smaller grammar surface.
- Core control flow: if / elif / else, while, for-in (over range or any iterable).
- Data: numbers, strings, booleans, null, lists (with slicing), dicts, tuples, sets, destructuring (including nested patterns and a single rest pattern `*rest`).
- Functions: defaults (lazy evaluation), keyword args, *varargs, **kwargs capture, and call-site * / ** unpacking.
- Assertions (`assert cond[, msg]`).
- Exceptions: `raise`, `try/except[/else][/finally]` with typed exceptions (`BaseException`, `ValueError`, `RuntimeError`), typed handlers (`except ValueError as e:`), and bare `raise` re-raise.
- Modules & imports: dotted and relative imports (`import pkg.mod`, `from . import sub`, `from ..pkg import name`), packages, star-import, lazy submodule loading on attribute access, module metadata (`__name__`, `__file__`, packages expose `__path__`). Configurable search path via `EL_PATH` and the CLI's `-I/--path` flag.
- Membership: `in`, `not in` for lists, strings, dict keys, and sets.
- Augmented assignment operators (`+= -= *= /= //= %= **=`).
- Built-ins: print, len, range, int, float, str, input, sum, min, max, append, pop, join, split, replace, strip, lstrip, rstrip, find, count, upper, lower, title, splitlines, isdigit, isalpha, isspace, abs, enumerate, zip, type, set, keys, values, items, get, union, intersection, difference, read_text, write_text, json_loads, json_dumps, read_json, write_json, sleep, time_now, getenv, math_pi, sqrt, sin, cos, sorted, map, filter, any, all, reduce, startswith, endswith.
- Comprehensions: list `[expr for x in xs if cond]`, dict `{k: v for x in xs if cond]`, and set `{expr for x in xs if cond}`; all support multiple `for`/`if` clauses (left-to-right nesting).
- Classes & objects: single inheritance, instance fields, methods (no explicit `self` parameter), constructor `__init__`, attribute access/set, and `super()`.
- With statement: context managers with `__enter__`/`__exit__(exc)` and exception suppression.
- Pattern matching: `match`/`case` with wildcard `_`, literals, variable bindings, tuple and dict patterns, OR-patterns (`p1 | p2`), tuple rest binding `(a, *mid, b)`, basic class patterns, and optional `if` guards.
- Better tracebacks: file/line aware error messages with call frames and code excerpts.
- Pure-Python implementation today; an experimental IR/VM exists for performance work.
 - Import performance: on-disk AST cache speeds up repeated imports by avoiding re-parsing unchanged modules (see Import caching below).

This is a maturing project with a focus on clarity and tooling. Stability is not guaranteed before 1.0.

## Install (editable dev)

- Requires Python 3.9+
- From the repo root:

```powershell
pip install -e .
```

This installs the `el` command and companion tools.

## Try it

- REPL:

```powershell
el
```

- Run a file:

```powershell
el run examples\hello.el
```

- Add to the module search path (in addition to `EL_PATH`):

```powershell
el run -I examples\extras\lib examples\use_lib.el
```

Tip: `EL_PATH` can also be set to a semicolon-separated list of directories on Windows to discover modules globally for your session.

Subcommands are strict about their flags by default. If you run into legacy scripts mixing flags, set `EL_RELAXED_SUBCOMMANDS=1` to downgrade to warnings while you migrate.

- Format files:

```powershell
el fmt examples\hello.el
el fmt --write src\**\*.el
el fmt --check examples\*.el
type examples\hello.el | el fmt -  # stdin -> stdout mode
el fmt --stdin -                     # explicit stdin flag alias
el fmt --diff src                    # show unified diff instead of printing formatted content
```

The formatter normalizes line endings to LF, converts leading tabs to 4 spaces, trims trailing whitespace, and ensures a single trailing newline. It is conservative and does not reorder code. You can ignore files/patterns by adding a `.elfmtignore` file with glob patterns.

- Lint code:

```powershell
el lint src tests
el lint --fail-on=warning src
el lint --format=json src > lint.json  # machine-readable output
el lint --format=json --json-summary src > lint_with_summary.json
el lint --quiet src  # suppress line-by-line text, use exit code only
el lint --summary src  # print diagnostics (unless --quiet) and a one-line summary
el lint --summary-only src  # only print a one-line summary
el lint --list-rules        # show rule codes, default severities, and descriptions
el lint --list-fix-macros   # list available fix macros and their expansions
el lint --explain-macro @empty-branches  # show what a macro expands to
el lint --explain=L1001     # explain a specific rule (text or --format=json)
el lint --explain-suppressions src  # list suppression directives found in files (text or --format=json)
el --config my/el.toml lint src   # use an alternate configuration file
el lint --color=always src  # force color in text output (auto|always|never)
el lint --fix src           # apply conservative auto-fixes (L2006, L3020–L3029, L3030–L3037) before linting
el lint --fix --fix-rules=L3023 src  # remove useless literal-only expression statements
el lint --fix --fix-rules "L3020 L3021" src  # space-separated also supported
el lint --fix --fix-rules=L2006 src  # remove unused simple import statements and single-name from-imports
el lint --fix-diff src      # preview auto-fixes as a unified diff (does not write)
type x.el | el lint --fix -        # stdin -> stdout (writes fixed source to stdout)
type x.el | el lint --fix-diff -   # stdin -> unified diff to stdout

# Macros for fix rules
# Use convenience macros to group related fixes:
#   @empty-branches   -> L3033,L3034,L3035,L3036,L3037
#   @redundant-parens -> L3026,L3027,L3028,L3029,L3030,L3031
#   @style-basics     -> L3020,L3023,L3025,L3032
#   @all-parens-and-branches -> L3026,L3027,L3028,L3029,L3030,L3031,L3033,L3034,L3035,L3036,L3037
#   @safe-default-fixes -> the default safe fixer set when using --fix without --fix-rules
# Examples:
#   el lint --fix --fix-rules=@empty-branches src
#   el lint --fix --fix-rules=@redundant-parens src
#   el lint --fix --fix-rules=@style-basics src
#   el lint --fix --fix-rules=@safe-default-fixes src

Unknown fix rules or macros emit a warning and are ignored.

### Tracing and post-run tools

The VM supports tracing and there are helper tools to analyze JSONL traces:

- Filter/aggregate: `python -m el.scripts.trace_grep`
- Concatenate rotated/gzipped traces: `python -m el.scripts.trace_cat`
- Tail with periodic stats: `python -m el.scripts.trace_tail`
- Summarize totals and grouped counts/sums: `python -m el.scripts.trace_stats`

See:
- docs/trace.md for flags, examples, and a jq cookbook
- docs/trace_predicates.md for the filter predicate language
- docs/json-fields.md for a quick reference of JSON/CSV shapes
- docs/schemas/ for JSON Schemas: grep aggregated, stats summary, tail snapshot, VM traces
- docs/debugger.md for the debugger (interpreter and VM: breakpoints, stepping, watches, JSON events)
- docs/debugger-json.md for pause event details and examples; schema at docs/schemas/debugger_pause_event.schema.json

### Language Server Protocol (LSP) — Production Ready

EL includes a full-featured Language Server that provides rich editor integration for VS Code, Neovim, and other LSP-compatible editors.

**Start the server**:

```powershell
python -m el.lsp_server
```

**Features** (all implemented and tested):
- **Diagnostics**: Real-time linting with rule codes and quick fixes
- **Navigation**: Go to definition, find references (scope-aware), call hierarchy, workspace symbols
- **Editing**: Smart completions with ranking, signature help, semantic highlighting (23 token types)
- **Refactoring**: Scope-aware rename with cross-file support
- **Code Folding**: Functions, classes, control blocks, imports
- **Performance**: Background workspace indexing (1000 files), persistent cache (5-15x faster restarts)

**Configuration**:
- Set `EL_LSP_DEBUG=1` for debug logging
- Configure via workspace settings or environment variables
- See docs/lsp-next-steps.md for detailed feature documentation
- See docs/lsp-implementation-complete.md for full implementation details

The LSP server provides a professional-grade development experience with zero external dependencies (pure Python stdlib).

### Profiling defaults via el.toml

Configure VM opcode profiling defaults in `el.toml` under `[profile]`. CLI flags override config when explicitly provided.

Keys:
- `enable` (bool): enable profiling by default
- `json` (bool): emit JSON instead of text
- `top` (int): top N ops (text mode only)
- `out` (str): write profile to file (use `-` or omit for stdout)
- `categories` (bool): include grouped category totals (text/JSON)
- `export` (str): one of `speedscope`, `chrome`, `collapsed`, `csv`
- `export_out` (str): target file for export (use `-` for stdout)
- `min_pct` (float): hide ops below this percentage of total
- `min_count` (int): hide ops with counts below this value
- `sort` (str): `name` or `count`
- `order` (str): `asc` or `desc`
- `quiet_summary` (bool): when exporting, suppress human-readable summary in stdout

Example:

```toml
[profile]
enable = true
json = true
export = "speedscope"
top = 10
```

### Trace defaults via el.toml

Configure VM tracing defaults in `el.toml` under `[trace]`. CLI flags override config when explicitly provided.

Keys:
- `enable` (bool): enable `--trace` by default
- `verbose` (bool): include stack/locals/upvalues snapshots
- `locals` (bool): include locals snapshot when verbose
- `upvalues` (bool): include upvalues snapshot when verbose
- `upvalues_names` (bool): include names for upvalues in verbose mode
- `repr_limit` (int|None): truncate long reprs in verbose snapshots
- `every` (int|None): print every Nth instruction
- `every_ms` (int|None): at most one record per N ms (time-based sampling)
- `labels` (bool): include label hints when ip targets a label
- `src` (bool): include source location when available
- `json` (bool): emit JSONL traces
- `json_lite` (bool): omit heavy fields in JSON (stack/locals/upvalues)
- `out` (str): write traces to this file (use `-` for stdout)
- `gzip` (bool): gzip-compress trace file (when not stdout)
- `max_bytes` (int|None): rotate by size
- `rotate_keep` (int): keep up to N rotated files
- `rotate_interval` (str|int|float|None): rotate periodically (sec|min|hour|day or number)
- `filter` (str): trace filter expression (op/fn/file filters, ip ranges)
- `tag` (str): user-provided tag included in JSON records
- `json_filter` (str): filter JSON fields when emitting JSON

Example:

```toml
[trace]
enable = true
json = true
out = "trace.jsonl.gz"
gzip = true
max_bytes = 10485760
rotate_keep = 5
labels = true
src = true
```

To ignore files during linting, add a `.ellintignore` file with glob patterns.

### Suppressions

- Inline (single line): add a comment with `ellint: disable=CODE1[,CODE2...]` on the same line.
- Next line: place `# ellint: disable-next=CODE1[,CODE2...]` on the line before.
- Whole file: add `# ellint: file-disable=CODE1[,CODE2...]` near the top.

Notes:
- The linter honors all three forms. The fixer honors inline `ellint: disable` comments on affected lines and file-level `file-disable` for matching rules. It also honors `disable-next` for a subset of conservative fixers (currently L3021, L3024, L3026–L3037) to avoid touching the very next construct when suppressed; other fixers continue to rely on linter-side suppression only.

#### Explain suppressions (CLI helper)

Use the CLI to inspect which suppression directives were detected in a file, including remapped line numbers when the source has leading blank lines:

```powershell
# Text mode
el lint --explain-suppressions path\to\file.el

# JSON mode
el lint --format=json --explain-suppressions path\to\file.el

# From stdin
type file.el | el lint --explain-suppressions -
```

Example JSON shape (use --effective-mode=code|physical to control how disable-next-effective is computed):

```
{
	"file.el": {
		"file_disable": ["L3027", "L3031"],
		"disable": { "12": ["L3026"] },
	"disable_next": { "20": ["L3032"] },
	"disable_next_effective": { "21": ["L3032"] }
	}
}
```

Line numbers reflect the original source by accounting for leading blank lines.

In text mode, a final summary line reports totals:

```
Summary: 12 file(s) scanned, 3 with file-disable, 5 inline directive line(s), 4 disable-next directive line(s)
```

JSON schemas
- Lint diagnostics: docs/schemas/lint-output.schema.json
- Formatter report: docs/schemas/formatter-report.schema.json
- Suppressions explainer: docs/schemas/suppressions-explainer.schema.json
 - Field guide: docs/json-fields.md (quick reference of JSON shapes)

Optional: validate outputs locally
- You can validate JSON outputs against these schemas using any JSON Schema Draft-07 validator. For example, with the ajv CLI installed:

```powershell
# Validate lint output
ajv validate -s docs/schemas/lint-output.schema.json -d lint.json

# Validate formatter report output
ajv validate -s docs/schemas/formatter-report.schema.json -d fmt-report.json

# Validate suppressions explainer output
ajv validate -s docs/schemas/suppressions-explainer.schema.json -d suppressions.json
```

#### Suppression precedence and scope

When multiple suppressions apply, precedence and scope are as follows:

- File-level: `# ellint: file-disable=...` suppresses matching rules for the entire file. It overrides line-level and next-line suppressions (i.e., the rule stays suppressed everywhere regardless of inline/next-line toggles).
- Inline (same line): `# ellint: disable=...` suppresses only the diagnostics/fixes for that specific line.
- Next line: `# ellint: disable-next=...` suppresses the next code-bearing line, skipping intervening blank or comment-only lines.
	- Configurable via `el.toml`:
		- `[lint] disable_next_mode = "code" | "physical"` (default: `code`).
		- `physical` maps to the immediate next physical line (legacy behavior), without skipping.
- Suppressions are per-rule; disabling one rule does not affect other rules.

Notes:
- The CLI helper reports line numbers remapped to the original file even if the internal preprocessor trimmed leading blank lines.
- "Next line" refers to the next code-bearing line after the directive in the preprocessed source; blank/comment-only lines between the directive and code are skipped. Set `disable_next_mode = "physical"` to use immediate-next-line semantics instead.
- To suppress a larger region, prefer file-level suppression or apply multiple targeted inline/next-line directives.

### Macro selection tips

- Prefer `@safe-default-fixes` to mirror the default `--fix` set.
- Use `@redundant-parens` and/or `@empty-branches` when you want tight control over structural edits vs. style.
- `@style-basics` focuses on low-risk readability tweaks (redundant bool comparisons, literal-only expressions, double negation, redundant pass).
- `@all-parens-and-branches` bundles both parentheses cleanups and empty-branch removals.

You can also configure these in `el.toml` under `[lint]`:

```
[lint]
fix = true
fix_rules = ["@safe-default-fixes"]

# or select a smaller set explicitly
# fix_rules = ["@style-basics", "L3021"]
```

### CLI tips

- Apply safe auto-fixes before linting with `el lint --fix`; preview them with `--fix-diff`.
- Stream from stdin/stdout by passing `--stdin` or using `-` as the path.
- Add import lookup paths for a single run with `-I <dir>`; set `EL_PATH` to persist across runs.
- For a full list of rules and which are fixable, run `el lint --list-rules` or `el lint --explain=<CODE>`.
- Speed up linting on larger trees with `--jobs N` or set `[lint].jobs = N` in `el.toml`.
```

The linter currently checks for:
- Undefined names (errors)
- Unused locals in functions (warnings)
- Shadowed variables (warnings)
- Shadowing builtins like 'len', 'print', 'str', etc. (warnings)
- Unused imports at module scope (warnings)
- Redefining imported names at module scope (warnings)
- Shadowing imported names in inner scopes (warnings)
- Duplicate dict keys in literals (warnings)
- Unreachable match cases in simple scenarios (literal/OR patterns and wildcard) (warnings)
- Constant conditions in if/while (warnings)
- Unreachable code in a block after return/raise/break/continue (warnings)
 - Unreachable elif/else after a constant-true branch (warnings)
 - Duplicate literals within a single OR-pattern (warnings)
 - Inconsistent return paths in a function (warnings)
 - Unused module-level variables (warnings)
 - Zero slice step (errors)
 - Unused comprehension variables (warnings)
 - Duplicate keyword argument in a call (errors)
	- Duplicate/conflicting keywords coming from '**' mappings in calls (errors)
		- Duplicate keyword inside a single '**' mapping (errors)
		- Conflicting keys across multiple '**' mappings or with earlier explicit keywords (errors)
	- Positional argument after a keyword argument in a call (errors)
	- Basic call signature validation for known callees (errors)
		- Too many positional arguments (L3014)
		- Missing required arguments (L3015)
		- Unexpected keyword arguments (L3016)
		- Multiple values for the same argument (L3017) — e.g., passing a parameter both positionally and via keyword
		- Diagnostics for user-defined functions include a compact signature string for clarity (e.g., "f(a, b, **kw)").
		- Nuance for user-defined callables with varargs/kwargs:
			- If a function declares *vararg, L3014 is not raised; extra positionals are accepted.
			- If it declares **kwvar, L3016 is not raised for unknown keywords; they are accepted.
			- Missing required parameters (L3015) and duplicate/multiple values (L3017) are still reported regardless of vararg/kwvar.
		- Notes: built-in signatures are modeled conservatively; user-defined callables are checked when resolvable in scope.
 - Redundant boolean comparisons (warnings)
	- L3020: comparing an expression to true/false via ==/!= is redundant
 - Unnecessary else after a guaranteed terminator in then-branch (warnings)
	 - L3021: else after a simple return/raise in the then-block
	 - el lint --fix can unwrap simple else blocks following a single-statement return/raise in the then-branch
	 - el lint --fix can remove redundant comparisons to true/false (==/!=)
	 - el lint --fix can remove useless literal-only expression statements (L3023) on single lines
	 - el lint --fix can remove unused simple import statements and single-name from-imports (L2006), conservatively
	 - el lint --fix can remove adjacent dead stores (L3022) where a simple assignment is immediately overwritten

Auto-fixes (quick reference)
- L2006: remove unused simple imports and single-name from-imports (skips grouped/star imports; respects inline ellint: disable)
	Also removes entire multi-name from-import lines when all names are unused; keeps the line if any name is used. Does not split lines.
- L3020: simplify redundant comparisons to true/false
- L3021: unwrap else when the then-branch is a single return/raise line
- L3022: drop immediately-overwritten simple assignments (dead store)
- L3023: remove single-line literal-only expression statements
 - L3024: replace simple return-boolean if/else with 'return cond' or 'return not cond'
 - L3025: simplify double negations (not not x -> x) for simple x (ident/attr/paren)
 - L3026: remove redundant parentheses in trivial if conditions (ident/attr only)
 - L3027: remove redundant parentheses in trivial while conditions (ident/attr only)
	- L3028: remove redundant parentheses in trivial return statements (ident/attr only)
	 - L3029: remove redundant parentheses in trivial assignments (ident/attr only)
	 - L3030: remove redundant parentheses in trivial for-in iterables (ident/attr only)
	 - L3031: remove redundant parentheses in trivial with statements (ident/attr only; preserves optional 'as')
	 - L3032: remove redundant 'pass' statements when a block also contains other statements
	 - L3033: remove empty else blocks (only pass/comments/blank)
	 - L3034: remove empty except blocks when safe (either multiple handlers remain or a finally exists)
	 - L3035: remove empty finally blocks (only pass/comments/blank; requires the try to have at least one except handler)
	 - L3036: remove empty try-else blocks (else contains only pass/comments/blank)
	 - L3037: remove empty elif blocks (only pass/comments/blank)

	Empty branches quick examples

	Before:

	```el
	if cond:
		do()
	else:
		pass

	try:
		do()
	except E:
		pass
	except F:
		handle()

	if a:
		do()
	elif b:
		pass
	else:
		do2()
	```

	After (with --fix or --fix-rules=@empty-branches):

	```el
	if cond:
		do()

	try:
		do()
	except F:
		handle()

	if a:
		do()
	else:
		do2()
	```

	Note: Empty finally blocks are only removed when the corresponding try has at least one except handler; try/finally without except is preserved.

Note: when removing empty branches (else/except/finally), inline comments inside those branches are removed along with the block. This is intentional and conservative; we avoid hoisting comments to prevent changing code context.

Imports & search paths
- Use -I to add directories to the module search path for a single command:
	- el run -I extras\lib myprog.el
	- el lint -I src -I vendor src
- You can also set EL_PATH (os.pathsep-separated) to persist additional search paths:
	- Windows PowerShell: $env:EL_PATH = "C:\\projects\\libs;D:\\more"
	- Linux/macOS: export EL_PATH="/opt/libs:/usr/local/share/el"
- When a module isn’t found, EL shows the list of searched paths and suggests using -I or EL_PATH.
	 - el lint --fix can remove adjacent dead stores (L3022) where an assignment is immediately overwritten
	- Inconsistent return analysis understands simple try/except/else/finally
	- Duplicate match literals now hint the first line where each literal appeared
 - Dead stores (warnings)
	 - L3022: value is written and then overwritten without being read in between (conservative, straight-line detection; skips complex flow merges)
 - Useless expression statements (warnings)
	 - L3023: a top-level expression statement that’s purely a literal value (including fully-literal collections or interpolated strings) has no effect
	- Method call checks (errors)
		- L3014–L3017 also apply to methods when the receiver type is resolvable; L3018 flags an unknown method on a known class/instance (with "did you mean?" suggestions when appropriate). Receiver type is inferred conservatively from simple constructor assignments (x = C(...)), self inside methods, and simple aliases (y = x). Inheritance and super().method(...) are supported.
		- For methods with *vararg/**kwvar, the same nuance as functions applies: extra positionals are accepted with *vararg; unknown keywords are accepted with **kwvar; missing requireds and duplicate values are still reported.
	 Notes: method analysis is conservative; we infer `x` is a `C` instance for `x = C(...)`, and resolve `self` inside methods. Complex flows and varargs/kwargs methods are skipped.
You can list all rules with code, default severity, and descriptions:

```powershell
el lint --list-rules
el lint --format=json --list-rules
el lint --format=json --explain=L3009
```

There’s also a generated reference in docs/rules.md (kept in sync via a small script). To regenerate it:

```powershell
python -m el.scripts.generate_rules_md > docs/rules.md

Note: This repo intentionally avoids CI. Run tests locally with `pytest -q`.

### Import caching (AST cache) and VM bytecode cache

- The interpreter writes a small per-module cache next to source files under `__elcache__/`.
		- You can disable this cache when needed.
			- Environment variable: set `EL_DISABLE_AST_CACHE=1` (or `true/yes/on`) to disable reads/writes for the current process.
			- CLI flags (run): `--no-ast-cache` to disable, `--ast-cache` to enable for the current run (interp engine).
			- Config file: in `el.toml`, set under `[cache]` either `disable = true` or `enable = false` to set the default.
		- Precedence: CLI flag overrides config; environment variable always wins to disable even if the CLI tries to enable.
	- By default, the cache is enabled.

- When running with the VM engine, EL can also cache compiled bytecode (IR `Chunk`) next to source files under `__elcache__/` using the `.elbc` extension.
	- Controls:
		- Environment variable: set `EL_DISABLE_BC_CACHE=1` (or `true/yes/on`) to disable for the current process.
		- CLI flags (run): `--no-bc-cache` to disable, `--bc-cache` to enable for the current run (vm engine).
		- Config file: in `el.toml`, under `[cache]` set `bc_disable = true` or `bc_enable = false` to disable by default; `bc_enable = true` to enable.
		- Precedence: Environment disable > CLI flag > config.
	- By default, the bytecode cache is enabled.
	- Invalidation is conservative and based on EL version, Python minor version, and source mtime/size; stale or corrupted cache files are ignored automatically.

Troubleshooting:
- If you suspect a bad cache, delete the `__elcache__` folders or run once with `EL_DISABLE_AST_CACHE=1` (AST) or `EL_DISABLE_BC_CACHE=1` (VM) to bypass it.
- Permissions or read-only folders may prevent cache writes; operation still succeeds since caching is best-effort.
- Cache keys include the source file size and mtime, Python minor version, and EL version to avoid stale reuse.
- On load, if the cache matches, the parsed AST is loaded directly; otherwise the module is re-lexed/parsed and the cache is refreshed.
- The cache is best-effort; failures to read/write are ignored.

Cache maintenance:
- You can clean caches with the CLI:
	- Remove under current directory: `el cache`
	- Remove under specific paths: `el cache path/to/project another/dir file.el`
	- JSON summary: add `--format=json` to get a machine-readable report of removed directories/files.
	- Status only: list cache directories and sizes with `el cache --cache-status` (honors paths like above).
	- Dry run: preview deletions with `el cache --cache-dry-run`.
```


<!-- Contributor guide removed: this is a personal project, no external contribution process. -->


You can suppress specific diagnostics inline:

```
import x  # ellint: disable=L2006
# ellint: disable-next=L1001
print(y)
def f(a):  # ellint: disable=L2001
	b = 1
	return a
```

Notes:
- Unused parameters/locals whose names start with `_` are ignored by convention.
- Tools embedding the linter can enable/disable rules programmatically via the `rules` argument to `lint_source`.

File-level suppression (applies to the whole file):

```
# ellint: file-disable=L2009
```

You can also enable/disable specific rules via `el.toml`:

```
[lint.rules]
L2005 = true   # builtin shadowing
L2006 = true   # unused imports
# Set to false to disable a rule
```

You can override diagnostic severities:

```
[lint.levels]
L2001 = "error"   # treat unused locals as errors
L3003 = "warning" # ensure constant condition stays a warning
```

Other `el.toml` options:

```
# Default for `el run` when --opt not passed explicitly
[run]
opt = true

# Optimizer guardrails (applied when optimization is enabled)
[opt]
max_str_concat_len = 1024       # cap folding of string literal concatenations
max_interp_join_len = 4096      # cap folding of fully-literal interpolated strings
max_membership_rhs_len = 64     # fold `x in y` only if RHS is this small or smaller
max_string_repl_len = 4096      # cap total size for folding string replication
max_seq_repl_elems = 4096       # cap total elements for folding list/tuple replication
max_seq_concat_elems = 4096     # cap total elements for folding list/tuple concatenation
max_reduce_elems = 1024         # cap elements for reductions like sum()

# Optional per-fold toggles (all default to true)
fold_short_circuit = true
fold_not_bool = true
fold_len = true
fold_str_methods = true
fold_concat = true
fold_membership = true
fold_interp = true
fold_string_repl = true
fold_slicing = true
fold_seq_repl = true
fold_seq_concat = true
fold_sum = true                  # enable folding for sum over small literal lists/tuples (with optional literal start value)
fold_any_all = true              # enable folding for any/all over small literal lists/tuples
fold_min_max = true              # enable folding for min/max over literal args or small literal lists/tuples
fold_dict_get = true             # enable folding for get(d, key[, default]) on small literal dicts
fold_sorted = true               # enable folding for sorted(seq[, reverse=<bool>]) on small literal lists/tuples (reverse keyword only)
fold_range = true                # enable folding for range(...) to small literal lists
fold_bool = true                 # enable folding for bool(x) when x is a literal or literal collection
fold_reversed = true             # enable folding for reversed(seq) when seq is a literal list/tuple of literals
fold_casts = true                # enable folding for int/float/str on literal values (size-guarded for str)
fold_set = true                  # enable folding for set(list/tuple) on small literal sequences
fold_math = true                 # enable folding for sqrt/sin/cos on literal numbers
fold_set_ops = true             # enable folding for union/intersection/difference on literal sets/lists/tuples
fold_chained_cmp = true         # enable folding for chained comparisons with all-literal operands

# Formatter configuration
[fmt]
tab_width = 4
ensure_final_newline = true
max_trailing_blank_lines = 1  # 0 => exactly one newline at EOF; 1 => keep one blank line after; default preserves legacy behavior
ignore = ["vendor/**", "**/build/**"]

# Linter configuration
[lint]
ignore = ["vendor/**"]
fail_on = "warning"  # treat warnings as failing
quiet = true          # default for --quiet when not specified on CLI
color = "auto"        # default for --color when not specified (auto|always|never)
summary = true        # default for --summary when not specified
summary_only = false  # default for --summary-only when not specified
fix = false           # default for --fix when not specified
fix_rules = ["L3020", "L3023"]  # default set of fix rules when --fix-rules not specified; accepts list or comma-separated string
jobs = 4              # optional parallel lint workers (ignored when --fix/--fix-diff are used). CLI --jobs overrides this.

[lint.rules]
L2005 = true
L2006 = true
```

- Optional optimizations:

```powershell
el run --opt examples\compute.el
```

This enables a conservative AST pass that folds constant expressions and some interpolated strings. It also folds:
- simple boolean short-circuit when the left side is a literal (e.g., `false and X`, `true or X`)
- unary `not` on boolean literals
- `in` membership when both operands are literals, with safety guardrails (only if the right-hand side is small)
- `len()` on literal strings, lists, and tuples
 - small string replications like `"x" * 3` under a size cap
 - list/tuple replications such as `[1,2] * 3` or `2 * ("a","b")` under a total-elements cap
 - simple slicing on literal strings/lists/tuples when indices are literal ints
 - membership when RHS is a small literal list/tuple/set/dict (keys) with all-literal elements
 - list/tuple concatenation when both sides are literal sequences under a total-elements cap
- literal string startswith/endswith when both receiver and argument are literals (including built-in forms)
- literal string find/count when receiver and argument(s) are literals (including built-in forms)
- literal string replace when receiver and arguments are literals (including built-in form), under a small result-size cap
- literal string title() when receiver is a literal (including builtin form)
 - join(sep, items) when sep and all items are literals (size-guarded)
 - split(s[, sep]) when arguments are literals
 - sum over small literal lists/tuples (with optional literal start value)
 - any/all over small literal lists/tuples
 - min/max over literal lists/tuples or literal args — toggle: fold_min_max, limit: max_reduce_elems
 - dict helpers on literal dicts under size caps: keys/values/items (values/items require literal values); get(d, key[, default]) when dict, key, and default (if present) are literals
 - abs on literal numbers; sorted on small literal lists/tuples without key (optional literal reverse via keyword only)
 - range() with literal args to a small list
 - bool() on literals and literal collections; reversed() on literal lists/tuples
 - int/float/str on literal values; list/tuple/dict no-op casts on literal sequences; materialize list(tuple-of-literals) and tuple(list-of-literals); set(list/tuple) on small literal sequences
 - dict from literal pairs (list/tuple of 2-tuples) — under small size caps
 - sqrt/sin/cos on literal numbers; union/intersection/difference on literal collections
 - chained comparisons like 1 < 2 < 3 when all operands are literals

Safety guardrails: very large constants are not folded to avoid code size bloat. For example, string concatenation is folded only up to a small size, small-literal membership folds only when the right-hand collection is small, and interpolated strings are folded only if the joined result stays below a cap. It’s opt-in and aims to preserve semantics.
You can tune these thresholds in `el.toml` under `[opt]`.

### Optimizer fold matrix (quick reference)

- Short-circuit and/or on literal left — toggle: fold_short_circuit (default true)
- not on boolean literal — toggle: fold_not_bool
- len on literals (str/list/tuple/set/dict) — toggle: fold_len
- Simple string methods on literal receivers (strip/lstrip/rstrip/lower/upper/title/splitlines/isdigit/isalpha/isspace) — toggle: fold_str_methods
- String concatenation of literals — toggle: fold_concat, limit: max_str_concat_len
- Interpolated strings with all-literal parts — toggle: fold_interp, limit: max_interp_join_len
- Membership `x in y` with small literal RHS — toggle: fold_membership, limit: max_membership_rhs_len
- String replication — toggle: fold_string_repl, limit: max_string_repl_len
- Literal slicing on str/list/tuple — toggle: fold_slicing
- List/Tuple replication — toggle: fold_seq_repl, limit: max_seq_repl_elems
- List/Tuple concatenation — toggle: fold_seq_concat, limit: max_seq_concat_elems
 - startswith/endswith on literal strings (method and builtin forms) — included in str method folds
 - find/count on literal strings (method and builtin forms) — included in str method folds
 - replace on literal strings (method and builtin forms) — included in str method folds; result size guarded by max_interp_join_len
 - title on literal strings (method and builtin forms) — included in str method folds
 - join(sep, items) with literal args — result size guarded by max_interp_join_len
 - split(s[, sep]) with literal args
- sum over literal lists/tuples (optional literal start) — toggle: fold_sum, limit: max_reduce_elems
 - any/all over literal lists/tuples — toggle: fold_any_all, limit: max_reduce_elems
 - min/max over literal lists/tuples or literal args — toggle: fold_min_max, limit: max_reduce_elems
 - dict get on literal dicts — toggle: fold_dict_get, limit: max_reduce_elems
 - sorted on literal lists/tuples — toggle: fold_sorted, limit: max_reduce_elems
 - range(...) to list — toggle: fold_range, limit: max_reduce_elems
 - bool(x) on literals/collections — toggle: fold_bool
 - reversed(seq) on literal lists/tuples — toggle: fold_reversed, limit: max_reduce_elems
 - int/float/str on literals — toggle: fold_casts, limit: max_interp_join_len for str
 - list/tuple/dict on literal sequences/mappings — toggle: fold_casts (no-op when already the same literal type; also materializes list(tuple-of-literals) and tuple(list-of-literals))
 - dict(list_of_literal_pairs)/dict(tuple_of_literal_pairs) — toggle: fold_casts, limit: max_reduce_elems
 - set(list/tuple) on literals — toggle: fold_set, limit: max_reduce_elems
 - sqrt/sin/cos on literals — toggle: fold_math
 - union/intersection/difference on literals — toggle: fold_set_ops, limit: max_reduce_elems
 - chained comparisons on literals — toggle: fold_chained_cmp

## Troubleshooting

- Module not found
	- Use `-I` to add search paths for the current invocation: `el run -I libs myprog.el`
	- Or set `EL_PATH` (Windows uses `;` to separate paths).
	- Verify relative imports run from within a package (has `__init__.el`).

- Formatter didn’t touch a file
	- It only changes whitespace normalization (leading tabs, trailing spaces, final newlines, line endings). You can configure `tab_width`, `ensure_final_newline`, and `max_trailing_blank_lines` via `el.toml`.
	- Use globs or directories: `el fmt --write src` (recurses for `*.el`).

## Example

File: `examples/loop.el`

```
# Comments start with #
# Compute the sum of 1..5 and print each step
sum = 0
for i in range(1, 6):
	sum = sum + i
	print(i, sum)
print("total:", sum)
```

## Language at a glance

- Values: int, float, str, bool, null
- Collections: list `[ ]`, dict `{ }`, tuple `( )`, set `{ }` (use `set()` for empty), destructuring (flat + nested)
- Arithmetic: `+ - * / // % **`
- Comparison: `== != < <= > >=`
- Logic: `and or not` (no `is`, no `or=` style compound statements)
- Slicing: `seq[start:end:step]` (all parts optional)
- Functions: `def name(args):` with defaults, `*rest`, `**kw`, call-time `f(*seq, **mapping)`
- Control flow: `if/elif/else`, `while`, `for x in range(...)` or any iterable
- Flow control: `break`, `continue`, `pass`, `return`, `assert`, `raise` / `try` blocks
- Membership: `x in seq`, `x not in seq`
- Errors: runtime exceptions with file/line-aware tracebacks and a short code excerpt
- Classes: `class Name[: Base]:` methods don't declare `self` (it's injected); `__init__` acts as constructor; access with `obj.attr`, set with `obj.attr = value`; `super()` for base calls.
- With statement: `with Manager() as x:` calls `__enter__` and `__exit__(exc)`; return truthy from `__exit__` to suppress exceptions.
- Pattern matching: `match expr: case pattern [if guard]: ...` with `_`, literals, variables, tuple and dict patterns, OR-patterns, tuple-rest `(a, *mid, b)`, and basic class patterns (e.g., `Point(x, y)` or `Rect(w: a, h: b)`).
- Imports: dotted and relative modules/packages, `from pkg import name`, star-import; extend the module search path via `EL_PATH` or the CLI flag `-I/--path`.

See `docs/language.md` for the full evolving spec.

## Lint Rule Reference

To list all available linter rules, their default severities, and descriptions, run:

```powershell
el lint --list-rules
el lint --format=json --list-rules
```

This information is generated from the tool itself to stay in sync with the code.

## Configuration precedence

- Command-line flags always override values from `el.toml`. Both `--flag value` and `--flag=value` forms are supported.
- When a flag isn’t provided, defaults are read from `el.toml` when available. Examples:
	- `el lint --color=always` overrides `[lint.color]`.
	- `el lint --summary-only` implies `--quiet` regardless of `[lint.summary]`.
	- `el run --opt` enables optimization regardless of `[run.opt]`.

## Tuning the optimizer

The optimizer is conservative by default and guarded to avoid changing behavior or exploding code size. You can tune guardrails and toggles under the `[opt]` table in `el.toml`:

- Limits (caps to avoid large folded constants):
	- `max_str_concat_len`, `max_interp_join_len`, `max_membership_rhs_len`, `max_string_repl_len`, `max_seq_repl_elems`, `max_seq_concat_elems`, `max_reduce_elems`.
- Toggles (enable/disable families of folds):
	- `fold_short_circuit`, `fold_not_bool`, `fold_len`, `fold_str_methods`, `fold_concat`, `fold_membership`, `fold_interp`, `fold_string_repl`, `fold_slicing`, `fold_seq_repl`, `fold_seq_concat`, `fold_sum`, `fold_any_all`, `fold_min_max`.

Recommended starting point (the defaults): enable all toggles and keep the caps shown in the README. If you work with large literals or want maximum predictability, consider lowering caps or disabling specific folds (e.g., `fold_concat = false`).

Example minimal config focusing on safety:

```
[opt]
max_str_concat_len = 256
max_interp_join_len = 1024
max_membership_rhs_len = 32
max_reduce_elems = 128
fold_concat = false
fold_seq_repl = false
```

JSON output tips:
- Use `--format=json` with `--json-summary` to wrap diagnostics with a summary block.
- Use `--format=json` with `--json-summary-only` to emit only a summary object (no diagnostics), useful for CI dashboards and quick counts.

## How EL differs from Python

Design trade-offs to keep EL smaller & easier:

| Aspect | Python | EL |
|--------|--------|----|
| Indentation | Significant | Significant (spaces only) |
| Data types (core) | Many (incl. set, complex, bytes) | Minimal (now includes set; no bytes) |
| OOP / Classes | Full class model | Implemented: single inheritance, methods (implicit `self`), `__init__`, `super()` |
| Exceptions | Rich hierarchy | `try/except/else/finally`, typed exceptions (`ValueError`, `RuntimeError`) |
| Imports / Modules | Full module system | Dotted and relative imports, packages, star-import, lazy submodule loading, `EL_PATH` |
| Comprehensions | list/dict/set comprehensions | list, dict, and set comprehensions with multiple `for`/`if` clauses |
| Generators / yield | Yes | No |
| With / Context mgr | Yes | Yes |
| Pattern matching | (Python 3.10+) | Yes: `match`/`case` with patterns incl. OR and tuple rest |
| Booleans | True / False | true / false (lowercase) |
| None | None | null |
| f-strings, format | Many string features | Interpolated strings `$"hi {name}"` |
| Mutability rules | Python semantics | Similar where types overlap |
| Evaluation of defaults | At def time | At call time (simpler mental model)
| Function params | Full (pos-only, kw-only, annotations) | Positional + defaults + *rest + **kw only |
| Augmented Assign | Many | Subset implemented |
| Error tracebacks | Detailed (files, lines) | File/line-aware with call frames |
| Standard library | Massive | Curated set (I/O, JSON, time, env, math, higher-order utils) |

Why this matters:
- Faster onboarding: fewer constructs to memorize.
- Pedagogical clarity: defaults evaluated at call time avoid surprises like Python's mutable default trap.
- Minimal mental model: no hidden descriptor / MRO / import system complexities yet.
- Hackability: codebase is small enough to read in one sitting; great for experimenting with language ideas.

## Why use EL?
Use EL if you want to:
- Learn how an interpreter (lexer → parser → AST → evaluator) fits together.
- Prototype simple algorithmic ideas in a sandboxed, intentionally tiny environment.
- Teach core programming concepts without overwhelming syntax.
- Experiment with language extensions (it's easy to add constructs).

Don't use EL if you need performance, libraries, concurrency, packaging, or production robustness—Python itself (or other languages) serve those needs better.

## Current limitations / roadmap (high-level)
- No bytes; limited string formatting beyond interpolation.
- No generators/yield or async.
- Class patterns are basic (no nested named positionals, limited destructuring across nested instances).
- Performance: pure tree-walk interpreter exists alongside an experimental bytecode VM with IR. Constant-folding pass exists but is intentionally conservative.
- ✅ **Tooling**: Formatter (whitespace normalization), linter (comprehensive rules with auto-fixes), **and production-ready LSP server** with full navigation, smart completions, semantic highlighting, and workspace indexing.

Planned next features (toward production readiness):
- Runtime/Performance:
	- ✅ Bytecode VM or IR + interpreter for speed (VM implemented)
	- ✅ Module import cache and optional compiled module cache; file-backed AST/opt cache keyed by mtime (implemented)
	- Broaden safe optimizations (boolean/not on literals, more string/interp folds, membership on small literals) with size/safety guardrails.
- Language/Spec:
	- Richer class patterns (named/positional combinations, nested instance destructuring).
    
- Tooling:
	- ✅ Configurable formatter/linter via `el.toml`; ignore files; CI-friendly `--check` output; JSON diagnostics for linting (implemented)
	- ✅ **Language Server Protocol (LSP)** — Full navigation, completions, refactoring, semantic highlighting (PRODUCTION READY)
	- Test runner in EL and an `assert` utilities module to dogfood the language.
- Packaging/Ecosystem:
	- ✅ Packaging/publishing story via pyproject.toml (implemented)
	- Bundling of .el modules, ahead-of-time bytecode cache (planned)
- Error UX:
	- ✅ Richer stack inspection APIs, deeper call frame surfacing, and code excerpts (implemented)

## Path toward a "real" language
To evolve from a teaching toy into a more practical language, upcoming milestones could include:
1. Stable specification & semantic versioning (freeze 0.2 feature set, design 0.3 roadmap).
2. Import & module system (namespaces, module cache, search path, simple standard library growth).
3. Typed exceptions & richer error objects (message, type name, maybe stack frames accessible via builtin).
4. Standard library expansion (math, filesystem sandbox, JSON, time) with clear minimal core vs optional modules.
5. Bytecode or IR layer for performance (compile AST to instructions, add simple VM loop, enable constant folding).
6. Tooling: formatter, linter (unused vars, shadowing), REPL enhancements (history, help, inspection).
7. Packaging story: el module distribution, command to bundle .el files, maybe ahead-of-time bytecode cache.
8. Testing framework in-EL (assert helpers / simple test runner) to dogfood language.
9. Optional static analysis (symbol resolution, basic type hints) without full type system.
10. Foreign function interface (controlled bridging to Python or a sandboxed host API) with safety constraints.

Strategic principles:
- Keep grammar small; add power via libraries not syntax bloat.
- Prioritize transparency (easy to read interpreter/VM) over heavy optimization until maturity.
- Maintain deterministic semantics; avoid implicit magic (e.g. no hidden coercions).
- Document every language change before merging (spec-first discipline).

See `docs/language.md` for the full spec. (A separate design/architecture doc may follow.)

<!-- Contributing section removed per project policy: personal project. -->

## License

MIT
