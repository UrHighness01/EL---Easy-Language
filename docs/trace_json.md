# JSON trace records (VM)

When `--trace-json` is enabled, the VM emits one JSON object per instruction (JSON Lines). The exact fields depend on whether `--trace-verbose` is enabled.

Common fields (both modes):
- schema_version: integer (currently 1)
- run_id: unique identifier of this trace session (string)
- ts_ns: monotonic nanoseconds since trace session start (integer)
- ip: integer instruction pointer (0-based)
- op: opcode name (string)
- arg: integer argument or null (when applicable)
- stack_size: current stack size after executing the instruction
- label: optional, present when `--trace-labels` and the current ip is a jump/handler target
- loc: optional, present when `--trace-src` and available; value is `[line, col]` or `[line]`
 - fn: optional, function name if executing inside a function
 - file: optional, file or chunk name when available
 - tag: optional, when `--trace-tag` is provided (free-form string for correlation)
 - locals_n: optional (non-verbose), number of locals in the active frame
 - upvalues_n: optional (non-verbose, when available), number of captured upvalues

Additional fields (verbose mode):
- stack: repr() snapshot of the value stack (string, possibly truncated by `--trace-repr-limit`)
- try_depth: number of try handlers active in the current frame (integer)
- locals: optional repr() snapshot of locals when `--trace-locals` is set
- upvalues: optional list of upvalue renderings when `--trace-upvalues` is set; when `--trace-upvalues-names` is also set, entries appear as `name=value`

Notes:
- Output is UTF-8 JSONL, one object per line, with ensure_ascii=false (so strings are not ASCII-escaped).
- When `--trace-out=FILE` is provided, trace output is written to that file; otherwise it is printed to stdout.
- JSONL is append-only; tools may tail and parse line by line.
- The `loc` field may be null if the compiler did not attach a source location to the instruction.

Lite mode (`--trace-json-lite`):
- When enabled with `--trace-json` and `--trace-verbose`, heavy fields are omitted from emitted records to reduce size. Specifically, `stack`, `try_depth`, `locals`, and `upvalues` are not present in the source JSON objects.
- Downstream tools that project these fields (e.g., `el-trace-grep --fields stack,locals`) will output them as `null` because the source fields are missing.
- Core fields (`schema_version`, `run_id`, `ts_ns`, `ip`, `op`, `arg`, `stack_size` and optional metadata like `fn`, `file`, `label`, `loc`, `tag`) are unchanged.

## Schema

- A minimal JSON Schema for single VM JSON trace records is available at `docs/schemas/trace-vm.schema.json`.
	Use any JSON Schema validator to spot breaking changes during pipeline integration.
