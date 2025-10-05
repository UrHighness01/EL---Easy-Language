# Trace predicate cookbook

This page collects practical examples for the JSON predicate language used by VM `--trace-json`, `trace_grep`, and `trace_tail`.

Quick reference
- Existence: `has(field)`
- String ops: `contains(f, "x")`, `startswith(f, "pre")`, `endswith(f, "suf")`, and case-insensitive variants: `icontains`, `istartswith`, `iendswith`
- Regex: `f~/^LOAD.*/i` (flags: `i` for case-insensitive)
- Numeric casts: `int(f)`, `float(f)`
- Length: `len(f)` or `length(f)`
- Ranges: `between(f, lo, hi)` (inclusive)
- Case transforms: `lower(f)`, `upper(f)`
- Null/missing: `coalesce(f, default)`

Common recipes
- Only arithmetic opcodes:
  - `op==ADD or op==SUB or op==MUL or op==DIV or op==MOD or op==FLOORDIV or op==POW`
  - Or wildcard via trace filter: `op=/^ADD|SUB|MUL|DIV|MOD|FLOORDIV|POW$/`
- Focus on a function by name (case-insensitive prefix): `istartswith(fn, "calc")`
- File filter: `file=/^examples\\/math\\/.*/`
- IP window: `ip>=50 and ip<=120`
- Large stacks: `stack_size>=10`
- Combine: `istartswith(fn, "foo") and op==JUMP and between(ip, 200, 400)`
- Records with labels only: `has(label)`
- Missing fields with defaults: `lower(coalesce(fn, "<unknown>"))=="main"`
- Length checks (e.g., locals snapshot): `len(locals)>=5`
- Numeric cast from strings: `int(ip)>=100` (safe when `ip` might be a string)

Time-based filtering
- Use CLI flags to filter on timestamps:
  - `--min-ts-ns N`: keep records where `ts_ns >= N`
  - `--since DUR`: keep records from the last duration relative to the maximum `ts_ns` across inputs (e.g., `10s`, `5m`, `2h`, `1d`)

Aggregation (trace_grep)
- Count by a single field: `--count-by op`
- Top N ascending or descending: `--top 10 --sort asc|desc`
- Count by multiple fields: `--count-by fn,op` results like `{ "value": [fn, op], "count": N }`

Tips
- For speed, use `--drop-non-json` when inputs may contain mixed lines.
- Use projections for clarity: `--fields ip,op,fn,ts_ns`.
- When combining multiple files, add `--with-rotated` to include `.1`, `.2`, ... siblings.
