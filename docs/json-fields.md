# CLI JSON outputs: field guide

This cheat sheet summarizes the JSON structures emitted by the CLI and points to the full schemas.

Schemas (Draft-07) live under `docs/schemas/`:
- Lint diagnostics: docs/schemas/lint-output.schema.json
- Formatter report: docs/schemas/formatter-report.schema.json
- Suppressions explainer: docs/schemas/suppressions-explainer.schema.json
 - Trace grep aggregated: docs/schemas/trace-grep-aggregated.schema.json
 - Trace stats summary: docs/schemas/trace-stats.schema.json
 - Trace tail snapshot: docs/schemas/trace-tail-snapshot.schema.json
 - VM trace record: docs/schemas/trace-vm.schema.json
 - Cache status: docs/schemas/cache-status.schema.json
 - Cache clean/prune: docs/schemas/cache-prune.schema.json
 - Debugger pause event: docs/schemas/debugger_pause_event.schema.json

## Debugger pause events

When running with `el run --debug --debug-json` the interpreter emits one JSON object per pause (to stderr). Fields:
- event: "pause"
- seq: integer (monotonic per session)
- file: string
- line: integer (1-based)
- function: string
- reason: "breakpoint" | "step" | "next" | "pause"
- engine?: "interp" | "vm"
- schema_version?: integer (>= 1)
- condition: string|null (the conditional expression for a breakpoint, when present)
- condition_error?: string (present when evaluating a conditional expression fails at pause time)
- watches: array of { expr: string, value: any }

Verbose mode (add `--debug-json-verbose`) includes extra fields:
- frames: array of { function: string, line: int, file: string }
- locals: object mapping variable names to JSON-serializable values
- locals_meta?: { names: boolean, includes_upvalues: boolean, scope: "function"|"module" } (VM only when `--debug-json-names`)
- breakpoints?: array of { index: int, file: string, line: int, condition: string|null } when `bl` is requested via `--debug-commands`

Schema: docs/schemas/debugger_pause_event.schema.json

Examples:
- docs/examples/debugger_pause_basic.json
- docs/examples/debugger_pause_vm_named.json
- docs/examples/debugger_pause_vm_closure_upvalues.json
- docs/examples/debugger_pause_with_breakpoints.json

## Lint (diagnostics array)

Shape when using `el lint --format=json` without summary:

- diagnostics: array of objects with fields
  - filename: string
  - line: integer (1-based)
  - level: "error" | "warning"
  - code: string (e.g., "L3026")
  - message: string

When `--json-summary` is supplied, output becomes an object with:
- diagnostics: array (as above)
- summary: object with
  - by_level: { error: int, warning: int }
  - by_code: { [rule]: int }
  - by_file: { [filename]: { error: int, warning: int, total: int } }
  - total: int

When `--json-summary-only` is used, only `summary` (above) is emitted.

See: docs/schemas/lint-output.schema.json

## Formatter report

When running `el fmt --format=json` across files, the CLI emits:
- files: array of objects
  - file: string
  - changed: boolean
  - written: boolean
  - diff?: string (present only when `--diff` and file changed)
  - output?: string (present when formatting stdin with `--stdin`)
- summary: object
  - scanned: int
  - changed: int
  - written: int

See: docs/schemas/formatter-report.schema.json

## Suppressions explainer

When running `el lint --format=json --explain-suppressions`, the CLI emits an object mapping file labels to details:
- [fileLabel]: object
  - file_disable: string[]
  - disable: { [line: string]: string[] }  // inline suppressions
  - disable_next: { [line: string]: string[] }
  - disable_next_effective: { [line: string]: string[] }

Line keys are strings to preserve exact mapping after adding offsets for leading blanks.
Use `--effective-mode=code|physical` to select how `disable_next_effective` is computed.

See: docs/schemas/suppressions-explainer.schema.json

## Validation tip

You can validate the CLI outputs with any Draft-07 validator. Example with `ajv`:

```powershell
ajv validate -s docs/schemas/lint-output.schema.json -d lint.json
ajv validate -s docs/schemas/formatter-report.schema.json -d fmt-report.json
ajv validate -s docs/schemas/suppressions-explainer.schema.json -d suppressions.json
ajv validate -s docs/schemas/debugger_pause_event.schema.json -d docs/examples/debugger_pause_basic.json
ajv validate -s docs/schemas/debugger_pause_event.schema.json -d docs/examples/debugger_pause_vm_named.json
ajv validate -s docs/schemas/debugger_pause_event.schema.json -d docs/examples/debugger_pause_with_breakpoints.json
```

## Trace grep (aggregated)

When running `el-trace-grep` with aggregations (e.g., `--count-by`, optional `--sum`), JSON outputs have two shapes:

- Unwrapped: an array of rows
  - Each row:
    - value: any (string, number, array for multi-key)
    - count: integer
    - percent?: number
    - sum?: number
    - sum_percent?: number

- Wrapped (when `--stats-tag` or `--wrap`): an object with
  - counts: array of rows (shape above)
  - tag?: string
  - trace?: string (when a single input file)
  - total_count: integer
  - total_sum?: number (when `--sum` is used)
  - generated_by: { tool: "trace_grep", version: string }

CSV/NDJSON: When `--format csv|ndjson` is used, output is not JSON-wrapped; CSV can omit headers with `--no-header`. When a wrapper is requested, JSON is forced regardless of `--format`.

Schema: docs/schemas/trace-grep-aggregated.schema.json

Example: docs/examples/trace_grep_aggregated.json

## Trace stats (summary)

`el-trace-stats` emits a JSON summary by default:

- total: integer
- min_ts_ns?: integer
- max_ts_ns?: integer
- duration_ns?: integer
- rate_per_sec?: number
- tag?: string
- trace?: string
- generated_by: { tool: "trace_stats", version: string }
- counts?: array of rows (same row shape as grep)

CSV/NDJSON: With `--format csv|ndjson`, only the counts rows are emitted (counts-only mode). Use `--no-header` to drop CSV header; `--quiet-notes` suppresses informational notes.

Schema: docs/schemas/trace-stats.schema.json

Example: docs/examples/trace_stats_summary.json

### Quick integration examples

Python (read wrapped counts):

```python
import json

with open("docs/examples/trace_grep_aggregated.json", "r", encoding="utf-8") as f:
  data = json.load(f)
counts = data["counts"] if isinstance(data, dict) else data
top = counts[:5]
print([(row["value"], row["count"]) for row in top])
```

Node (read NDJSON counts rows):

```js
import fs from 'node:fs';

const lines = fs.readFileSync('counts.ndjson', 'utf8').trim().split(/\r?\n/);
const rows = lines.map(l => JSON.parse(l));
console.log(rows.slice(0, 5).map(r => [r.value, r.count]));
```

## Trace tail (snapshot)

`el-trace-tail` can emit periodic stats snapshots (stderr or file):

- total: integer
- min_ts_ns?: integer
- max_ts_ns?: integer
- duration_ns?: integer
- rate_per_sec?: number
- tag?: string
- trace?: string
- emitted_ns: integer (monotonic now in ns)
- emitted_at: string (UTC ISO timestamp)
- generated_by: { tool: "trace_tail", version: string }
- window_count?: integer (when `--window-ms` is set)
- rate_window_per_sec?: number (when `--window-ms` is set)
 - rate_ema_per_sec?: number (when `--ema-alpha` is set)

Schema: docs/schemas/trace-tail-snapshot.schema.json

Example: docs/examples/trace_tail_snapshot.json

### CSV quick reference (grep/stats)

- Grep/Stats aggregated rows when using `--format csv`:
  - Header: `value,count[,sum][,percent][,sum_percent]`
  - Multi-key `value` is serialized as a JSON string (e.g., `["fn_name","op"]`).
  - Use `--no-header` to omit the header row.

## VM trace record

`el run --engine vm --trace --trace-json` emits one JSON object per instruction (JSONL). Fields:

- schema_version: integer (>= 1)
- run_id: string (per-run id)
- ts_ns: integer (monotonic since session start)
- ip: integer (instruction pointer)
- op: string (opcode)
- arg?: integer|null
- stack_size?: integer
- label?: string|boolean|null (label hint for jump/handler targets)
- loc?: [line, col] | [line] | null
- fn?: string|null (function name)
- file?: string|null (source filename)
- tag?: string|null (user tag)
- locals_n?: integer
- upvalues_n?: integer
- stack?: string (repr of stack snapshot)
- try_depth?: integer
- locals?: string|null (repr of locals snapshot)
- upvalues?: string[]|null (upvalues reprs)

Note: `--trace-json-lite` omits heavy fields (stack/locals/upvalues) even in verbose mode.

Schema: docs/schemas/trace-vm.schema.json

Example: docs/examples/trace_vm_record.json

## Cache maintenance (status/clean/prune)

### Status

`el cache --cache-status --format=json` emits:

- action: "cache.status"
- targets: string[]
- dirs: array of { dir: string, files: int, bytes: int }
- summary: { dirs: int, files: int, bytes: int }

Schema: docs/schemas/cache-status.schema.json

### Clean / Prune

`el cache [--cache-prune] --format=json` emits:

- action: "cache.clean" | "cache.prune"
- targets: string[]
- removed_dirs: string[]
- removed_files: int
- pruned_files: string[]  (present and empty when action == cache.clean)
- pruned_details: array of detail objects (present and empty when action == cache.clean)
- pruned_by: { header: int, name: int } (counts by pruning reason; present when action == cache.prune)
- failed: string[] (paths that failed removal)
- summary: { removed_dirs: int, removed_files: int, pruned_files: int }

Detail object shape (in `pruned_details`):
- path: string
- by: "header" | "name" (header-based mismatch vs filename-based)
- expected: { py: string, el: string }
- found: { py: string, el: string }

Schema: docs/schemas/cache-prune.schema.json

Note: You can limit targeted cache file types with `--cache-exts elc,elbc`.
`--cache-exts` accepts comma and/or whitespace separated values (duplicates ignored).

Examples:
- docs/examples/cache_status.json
- docs/examples/cache_prune.json

## Version and config

### Version (JSON)

`el --version-json` emits:

- action: "version"
- el_version: string
- python: { tag: string, version: string }

### Print config

`el --print-config` emits:

- action: "print-config"
- config_path: string
- config_exists: boolean
- config: object (contents of el.toml if present)
- env: object (environment vars with prefix EL_)
- args: string[] (original CLI args)
- meta: { el_version: string, python: { tag: string, version: string } }

### Print effective config

`el --print-config-effective` emits:

- action: "print-config-effective"
- meta: { el_version: string, python: { tag: string, version: string } }
- cache: {
  ast_cache_enabled: boolean,
  bc_cache_enabled: boolean,
  env: { EL_DISABLE_AST_CACHE?: string, EL_DISABLE_BC_CACHE?: string },
  config: { disable?: boolean, bc_disable?: boolean },
  cli: { no_ast_cache?: boolean, ast_cache?: boolean, no_bc_cache?: boolean, bc_cache?: boolean }
}
- run: {
  engine: "interp" | "vm",
  trace: boolean,
  profile_vm: boolean,
  disasm: { enable: boolean, legend: boolean, repr_limit: number|null, loc: "show"|"hide" }
}
- lint: { fail_on: "error"|"warning", color: "auto"|"always"|"never", jobs?: number, fix: boolean, fix_rules?: string|string[] }

## Validation (trace examples)

Using `ajv`:

```powershell
ajv validate -s docs/schemas/trace-grep-aggregated.schema.json -d docs/examples/trace_grep_aggregated.json
ajv validate -s docs/schemas/trace-stats.schema.json -d docs/examples/trace_stats_summary.json
ajv validate -s docs/schemas/trace-tail-snapshot.schema.json -d docs/examples/trace_tail_snapshot.json
ajv validate -s docs/schemas/trace-vm.schema.json -d docs/examples/trace_vm_record.json
```
