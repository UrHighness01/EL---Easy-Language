# Tracing the VM

The VM provides lightweight execution tracing to help debug programs and the optimizer.

## Flags

- `--trace`: Print a simple per-instruction trace (`ip`, opcode, arg, stack size).
- `--trace-verbose`: Include a snapshot of the stack and try-stack depth.
- `--trace-locals`: With `--trace-verbose`, include a snapshot of locals.
- `--trace-upvalues`: With `--trace-verbose`, include captured upvalues (if available).
- `--trace-upvalues-names`: With `--trace-upvalues`, render captured upvalues as `name=value` pairs when names are available.
 - `--trace-repr-limit=N`: With `--trace-verbose`, truncate long repr() output of stack/locals/upvalues to N characters.
 - `--trace-every=N`: Only print every Nth instruction (sampling) to reduce noise on long runs.
 - `--trace-every-ms=M`: Emit at most one record per M milliseconds (time-based sampling). First record is always emitted.
 - `--trace-labels`: Include a label hint when the current instruction pointer is a jump/handler target.
 - `--trace-src`: Include source location information (if available) for each instruction.
 - `--trace-json`: Emit one JSON object per instruction (JSONL). Fields vary by verbosity.
	- `--trace-json-lite`: With `--trace-json`, omit heavy fields (stack/locals/upvalues) even in verbose mode to reduce output size.
	- `--trace-json-filter`: Filter JSON trace records by fields using a tiny predicate language, e.g. `stack_size>=5 and op==ADD` or `fn~/^Foo/`.
	 Helpers: `has(field)`, `contains(field, "sub")`, `startswith(field, "pre")`, `endswith(field, "suf")`, and case-insensitive variants `icontains`, `istartswith`, `iendswith`.
	 Numeric helpers: `int(field)`, `float(field)` casts for comparisons and range checks; `between(field, lo, hi)` for inclusive ranges; `len(field)`/`length(field)` for string/collection lengths.
	 String helpers: `lower(field)`, `upper(field)` apply case transforms before comparison; `coalesce(field, default)` substitutes `default` when the field is missing/null.
 - `--trace-out=FILE`: Write trace output to a file instead of stdout.
- `--trace-gzip`: When writing to a file, gzip-compress the output. Ignored for stdout (`-`).
- `--trace-max-bytes=N`: Rotate the trace file when it reaches N bytes. Creates `FILE.1`, `FILE.2`, ... up to `--trace-rotate-keep`.
- `--trace-rotate-keep=K`: Keep up to K rotated files (default: 5). Oldest files are shifted and overwritten.
- `--trace-rotate-interval=unit`: Time-based rotation. One of: `sec|min|hour|day`. When set, the VM will rotate at the boundary of the interval (e.g., hourly).
- `--trace-filter`: Filter emitted records. Example: `op=ADD,JUMP ip>=10 ip<=100`. Values can be quoted when they contain spaces, e.g. `file="Examples Folder/*"`.
 - `--trace-tag=NAME`: Attach a user-provided tag to each JSON trace record (field `tag`) to correlate sessions.

Filter examples

```powershell
# Only arithmetic operations
el run --engine vm --trace --trace-filter "op=ADD,SUB,MUL,DIV,MOD,FLOORDIV,POW" examples\arith.el

# Focus on a region of the program (instructions 50..120)
el run --engine vm --trace --trace-filter "ip>=50 ip<=120" examples\program.el

# Combine both
el run --engine vm --trace --trace-filter "op=JUMP,JUMP_IF_FALSE ip>=200" examples\control.el

# Only label target instructions (jump/handler destinations)
el run --engine vm --trace --trace-labels --trace-filter "label" examples\loops.el

# Wildcard by opcode prefix
el run --engine vm --trace --trace-filter "op=LOAD*" examples\vars.el

# Negated filters (exclude opcodes)
el run --engine vm --trace --trace-filter "op!=LOAD*" examples\vars.el

# Function and file filters (case-insensitive, allow/deny, wildcard prefixes)
el run --engine vm --trace --trace-json --trace-filter "fn=Foo*" examples\calls.el
el run --engine vm --trace --trace-json --trace-filter "file=examples/* fn!=Helper" examples\calls.el

# Regex filters (PCRE-like syntax via Python re). Use /pattern/flags with optional i for case-insensitive.
el run --engine vm --trace --trace-json --trace-filter "op=/^LOAD.*/i" examples\vars.el
el run --engine vm --trace --trace-json --trace-filter "fn=/^Foo/ fn!=FooBar" examples\calls.el
el run --engine vm --trace --trace-json --trace-filter "file=/^examples\\/subdir\\/.*/" examples\calls.el
```

Examples:

```powershell
el run --engine vm --trace --trace-verbose --trace-locals --trace-upvalues --trace-upvalues-names --trace-repr-limit=160 --trace-src examples\closures.el
el run --engine vm --trace --trace-json --trace-out=trace.jsonl examples\arith.el   # JSONL to file
# Use '-' to force stdout for outputs
el run --engine vm --trace --trace-json --trace-out=- examples\arith.el
```

## Tips

- Traces are best for small snippets. For large runs, consider using `--disasm` to inspect the IR first.
- Upvalues are shown for frames created from `FunctionValue`/`Closure` with `upvalue_names`. The trace prints their values in order.
- For readability, disassembly can be configured to use a label legend and truncated reprs (see below).
 - When `--trace-src` is enabled and the compiler included source locations in IR instructions, the trace will append a `loc=@(line:col)` marker per instruction.
 - You can set defaults for trace behavior in `el.toml`:

```toml
[trace]
enable = false
verbose = false
locals = false
upvalues = false
upvalues_names = false
repr_limit = 120
every = 0
every_ms = 0
labels = false
src = false
json = false   # enable JSONL output by default
json_lite = false  # when true, omit heavy fields in JSON traces
out = "trace.jsonl"  # write traces to this file by default
gzip = false         # gzip-compress trace file
max_bytes = 10485760 # rotate after ~10MB. Omit to disable rotation
rotate_keep = 5      # keep up to 5 rotated files
# Optional time-based rotation. Use one of: sec|min|hour|day
rotate_interval = "hour"
json_filter = "stack_size>=5 op==ADD"  # optional JSON field filter (when using --trace-json)
```

See `docs/trace_json.md` for a brief schema of JSON trace records. For predicate examples, check `docs/trace_predicates.md`.

Schemas for tool outputs:

- Stats summary: `docs/schemas/trace-stats.schema.json`
- Tail stats snapshot: `docs/schemas/trace-tail-snapshot.schema.json`
- Grep aggregated output: `docs/schemas/trace-grep-aggregated.schema.json`

Helper: concatenate rotated/gzipped traces

- A small utility `python -m el.scripts.trace_cat <trace.jsonl[.gz]> [--out OUT.jsonl]` reads the base file and any rotated siblings
	(`.1`, `.2`, ...) in order, auto-detecting gzip format by extension or magic header. Useful for quick ad‑hoc analysis.

Helper: filter traces post-run

 - Use `python -m el.scripts.trace_grep --predicate "lower(fn)==foo and op==ADD" trace.jsonl[.gz] --with-rotated --out out.jsonl`
	 to apply the same JSON predicate language on existing trace files.
	 Options:
	 - `--fields ip,op,fn,ts_ns` to project only specific fields
	 - `--pretty` to pretty-print JSON
			- `--count-by FIELD` to aggregate counts by a field
		- `--count-by f1,f2` to aggregate by multiple fields; each result has `{"value": [f1, f2, ...], "count": N}`
					- `--sum FIELD` to also compute sums of a numeric field (works alone or with `--count-by`); add `--sum-percent` to include percentage of each group's sum
		 - `--top N` and `--sort asc|desc` to control aggregation output
		 - `--sort-by count|sum` to choose primary metric for ordering when using `--count-by` (defaults to sum when `--sum` is used, else count)
		 - `--percent` to include a percentage per group when using `--count-by`
	- `--stats-tag TAG` to wrap aggregated outputs with metadata (`tag`, and `trace` when a single file is provided). Defaults can come from `el.toml` `[trace_tools].tag`.
	- `--wrap` to force the metadata wrapper even without `--stats-tag` (includes `trace` when a single file is provided). When wrapped, aggregated outputs also include `generated_by` (tool/version) and totals: `total_count` and, when using `--sum`, `total_sum`.
	- `--format json|ndjson|csv` for aggregated outputs. Default is `json`.
	  - `ndjson` emits one JSON object per line for each aggregated row.
	  - `csv` writes a header and rows with columns: value,count[,sum][,percent][,sum_percent]; multi-field values are serialized as JSON strings in the value column.
	  - When a metadata wrapper is requested via `--stats-tag` or `--wrap`, JSON is forced.
	  - `--no-header` omits the CSV header row.
	  - `--quiet-notes` suppresses informational notes written to stderr in special cases (e.g., wrapper forcing JSON).
	 - `--min-ts-ns N` to keep records with `ts_ns >= N`
	 - `--since DUR` to keep records from the last duration relative to the maximum `ts_ns` across inputs (e.g., `10s`, `5m`, `2h`, `1d`)

	 When `--sum` is used with `--count-by`, sorting prefers the sum by default for result ordering; otherwise it sorts by the count as before. Non-numeric values are treated as 0 for summing.

	 Stdin: You can pass `-` to read from stdin pipelines. Constraints: `--with-rotated` and `--since` are not supported with stdin; use `--min-ts-ns` instead for time filtering.

	Helper: summarize traces

	- Use `python -m el.scripts.trace_stats TRACE.jsonl[.gz] [--with-rotated]` to get a quick JSON summary with:
		- `total` records, `min_ts_ns`, `max_ts_ns`, `duration_ns`, and `rate_per_sec`
		- Optional counts via `--count-by FIELD` or `--count-by f1,f2` with `--top N` and `--sort asc|desc`; add `--percent` to include a percentage per group; add `--sum FIELD` to include sums per group; add `--sum-percent` to include each group's share of the total sum; use `--sort-by count|sum` to choose ordering metric
		- Filters: `--predicate`, `--min-ts-ns N`, `--since DUR` (like grep; stdin supports `--min-ts-ns` only)
		- Metadata: `--stats-tag TAG` to include a custom `tag` (can default from `[trace_tools].tag`); summary also includes `trace` when a single file is provided; provenance `generated_by` with tool name and version is added
		- Formats: `--format json|ndjson|csv` affects counts output when present.
			- Default `json`: counts included inside the summary object as `counts`.
			- `ndjson`: emits only counts rows, one JSON object per line (summary omitted).
			- `csv`: emits only counts rows with header: value,count[,sum][,percent][,sum_percent] (summary omitted).
			- `--no-header` omits the CSV header row; `--quiet-notes` suppresses informational notes on stderr about counts-only mode.
	- Output is a single JSON object; write to a file with `--out OUT.json`.

	Helper: tail traces live

	- Use `python -m el.scripts.trace_tail TRACE.jsonl[.gz]` to follow a live trace file. Options:
		- `--no-follow` to read current content and exit (batch mode)
		- `--from-start` to start at the beginning rather than current end when following
		- `--with-rotated` (batch mode) to include `TRACE.jsonl.1`, `.2`, ... until a gap
		- `--predicate`, `--fields`, `--pretty`, `--drop-non-json` like `trace_grep`
		- `--poll-ms N` to adjust follow polling (default 200ms)
	- `--max-records N` to limit emitted records (useful in scripts/tests)
	- `--min-ts-ns N` to keep only records with `ts_ns >= N`
	- `--since DUR` to keep records from the last duration relative to the maximum `ts_ns` currently present in the file (e.g., `30s`, `5m`)
	- `--stats` to emit stats snapshots: in batch mode a single snapshot at exit; in follow mode periodic snapshots every `--stats-interval-ms` (default 1000ms). Use `--stats-to PATH` to write JSON lines to a file; otherwise snapshots are written to stderr.
	- `--stats-pretty` to emit a human-readable one-line snapshot to stderr when not using `--stats-to`.
	- `--no-stats-pretty` to disable auto-pretty on TTYs (falls back to JSON on stderr when not using `--stats-to`).
	- `--stats-tag TAG` to annotate snapshots with a custom tag. Snapshots also include the trace filename in `trace`.
	- `--window-ms N` to include a sliding-window rate and count over the last N milliseconds based on ts_ns. Adds `window_count` and `rate_window_per_sec` to snapshots.
	- `--ema-alpha A` to compute an exponential moving average of instantaneous event rate with smoothing factor A in (0,1]. Adds `rate_ema_per_sec` to snapshots.

	Config defaults (optional) in `el.toml` under `[trace_tools]`:

	```toml
	[trace_tools]
	# default session tag for tools (tail/grep/stats) when not set via CLI
	tag = "dev"
	# force pretty snapshots by default (stderr only)
	stats_pretty = true
	# disable auto-pretty behavior on TTYs
	auto_pretty = false
	```
	- `--quiet` to suppress streaming of trace records (useful when you only want stats). Shorthand: `--stats-only` equals `--stats --quiet`.

	Examples:

	- Batch read last 5s with stats only to file:

	  `el-trace-tail --no-follow --since 5s --stats --stats-to stats.jsonl --quiet trace.jsonl`

	- Follow with periodic human-readable stats every 2s:

	  `el-trace-tail --stats --stats-interval-ms 2000 --stats-pretty trace.jsonl`

## Recipes

- Top N ops by count with percentages:

	`python -m el.scripts.trace_grep --count-by op --top 10 --percent trace.jsonl --out top_ops.jsonl`

- Sum time per function and show share of total time:

	`python -m el.scripts.trace_grep --count-by fn --sum dur_ns --sum-percent --sort-by sum trace.jsonl --out fn_time.jsonl`

- Quick summary with grouped counts and sums (sorted by sum):

	`python -m el.scripts.trace_stats trace.jsonl --count-by op --sum dur_ns --sort-by sum --out stats.json`

- Tail last 5s of activity and emit stats snapshots as JSON:

	`python -m el.scripts.trace_tail --no-follow --since 5s --stats --stats-to stats.jsonl trace.jsonl`

Snapshot fields include: `total`, `min_ts_ns`, `max_ts_ns`, `duration_ns`, `rate_per_sec`, emission metadata `emitted_ns` (monotonic) and `emitted_at` (UTC ISO), provenance `generated_by` (tool and version), and optional static metadata like `trace` (filename) and `tag` (from `--stats-tag`).

When `--window-ms` is used, snapshots additionally include `window_count` and `rate_window_per_sec` computed over the last N milliseconds ending at the most recent ts_ns seen. When `--ema-alpha` is used, snapshots also include `rate_ema_per_sec`.

	Tip: if installed via package, console scripts may be available: `el-trace-grep`, `el-trace-cat`, `el-trace-tail`.

	### Convenience wrapper: trace-toolbox

	A small helper lives at `scripts/trace_toolbox.py` to streamline common flows:

	- Top N opcodes by count with percents:

		`python scripts/trace_toolbox.py top-ops --top 10 --format csv --no-header trace.jsonl`

	- Sum a numeric field by group and sort by sum:

		`python scripts/trace_toolbox.py sum-by --group-by fn --sum-field dur_ns --sum-percent --format ndjson trace.jsonl`

	- Tail with periodic stats and a 30s sliding window rate:

		`python scripts/trace_toolbox.py tail-window --stats-pretty --window-ms 30000 trace.jsonl`

	- Compose filter → summarize in one go (dry run to preview):

		`python scripts/trace_toolbox.py --dry-run compose --predicate "op==ADD" --count-by fn --top 5 trace.jsonl`

	- Compose with time window and CSV output without header:

		`python scripts/trace_toolbox.py --dry-run compose --since 10s --sum-field dur_ns --sum-percent --sort-by sum --format csv --no-header trace.jsonl`

### Choosing a rate metric

- rate_per_sec: Global average over the full observed duration (from min_ts_ns to max_ts_ns). Stable but slow to reflect changes.
- rate_window_per_sec: Recent activity over the last N ms (`--window-ms`). Good for bursty workloads; choose window to balance noise vs responsiveness.
- rate_ema_per_sec: Exponential moving average of instantaneous rates (`--ema-alpha` in (0,1]). More responsive than global, smoother than a short window. Larger alpha reacts faster.

### jq cookbook (quick filters)

- Top 5 groups from NDJSON counts (grep/stats in ndjson mode):

	`jq -c '.[0:5]' counts.ndjson`

- Filter groups with sum > 1e6 from NDJSON rows:

	`jq -c 'select(.sum != null and .sum > 1e6)' counts.ndjson`

- Extract rate fields from tail snapshots stream:

	`jq -c '{t: .emitted_at, rate: .rate_per_sec, win: .rate_window_per_sec, ema: .rate_ema_per_sec}' stats.jsonl`

Additional quick recipes:

- CSV for spreadsheets without header row:

	`python -m el.scripts.trace_grep --count-by op --format csv --no-header trace.jsonl > ops.csv`

- NDJSON rows for streaming post-processing (no wrapper):

	`python -m el.scripts.trace_grep --count-by fn --sum dur_ns --format ndjson trace.jsonl | jq -c 'select(.sum>1e6)'`

- Suppress informational notes on stderr (quiet notes):

	`python -m el.scripts.trace_stats --count-by op --format csv --quiet-notes trace.jsonl > counts.csv`

- Windowed rates over last 30s while following:

	`python -m el.scripts.trace_tail --stats --window-ms 30000 trace.jsonl`

## Disassembly helpers

The disassembler has helpful options:

- Show constants table: `--disasm --disasm-consts`
- Color output: `--disasm --disasm-color`
- Append label legend: `--disasm --disasm-legend`
- Truncate long reprs: `--disasm --disasm-repr-limit=120`
- Column alignment: `--disasm --disasm-columns`
- Blocks view: `--disasm --disasm-blocks`
- Style presets: `--disasm --disasm-style columns` (compact|columns|blocks|columns+legend|blocks+columns)
- Write to file: `--disasm --disasm-out=FILE`
 - Disable modes explicitly (override config): `--disasm-no-columns`, `--disasm-no-blocks`
 - Column-aligned view and block grouping can be enabled from el.toml:
	 [disasm]
	 columns = true   # align opcode/arg columns
	 blocks = true    # group by label blocks with headers

You can also configure defaults in `el.toml`:

```toml
[disasm]
legend = true       # append a legend of jump labels
repr_limit = 120    # truncate constant repr() to N chars (omit to disable)
# Color control (optional): auto|always|never. If unset, defaults to auto (TTY-aware)
color = "auto"
# Show/hide source locations; accept boolean or string values
loc = "show"  # or "hide"
# Formatting presets (optional)
style = "compact" # or "columns" or "blocks"
columns = true     # fine-grained toggles still supported
blocks = false

Note: CLI flags override config. For example, if `columns=true` in el.toml, you can disable it for a run with `--disasm-no-columns`.
```
