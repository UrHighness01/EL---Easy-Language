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
out = "trace.jsonl"  # write traces to this file by default
gzip = false         # gzip-compress trace file
max_bytes = 10485760 # rotate after ~10MB. Omit to disable rotation
rotate_keep = 5      # keep up to 5 rotated files
# Optional time-based rotation. Use one of: sec|min|hour|day
rotate_interval = "hour"
json_filter = "stack_size>=5 op==ADD"  # optional JSON field filter (when using --trace-json)
```

See `docs/trace_json.md` for a brief schema of JSON trace records.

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
	 - `--top N` and `--sort asc|desc` to control aggregation output
	 - `--min-ts-ns N` to keep records with `ts_ns >= N`
	 - `--since DUR` to keep records from the last duration relative to the maximum `ts_ns` across inputs (e.g., `10s`, `5m`, `2h`, `1d`)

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

	Tip: if installed via package, console scripts may be available: `el-trace-grep`, `el-trace-cat`, `el-trace-tail`.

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
