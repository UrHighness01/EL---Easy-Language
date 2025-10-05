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
 - `--trace-out=FILE`: Write trace output to a file instead of stdout.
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
json_filter = "stack_size>=5 op==ADD"  # optional JSON field filter (when using --trace-json)
```

See `docs/trace_json.md` for a brief schema of JSON trace records.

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
