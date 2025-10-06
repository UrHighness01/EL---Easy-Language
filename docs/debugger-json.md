# Debugger JSON events

EL can emit machine-readable JSONL pause events when the debugger is enabled with `--debug-json`.
This applies to both the interpreter and the VM. In JSON mode, events are emitted to stderr and you control execution with `--debug-commands`.
In text mode (no `--debug-json`), both engines provide an interactive prompt.
Each pause prints exactly one JSON object to stderr, one per line.

- Basic mode: `--debug-json` prints core fields only.
- Verbose mode: add `--debug-json-verbose` to include stack frames and current locals.
 - VM-only enrichment: add `--debug-json-names` alongside `--debug-json-verbose` (and `--engine vm`) to include named locals and upvalues when available.

Minimal event schema (draft-07): see `docs/schemas/debugger_pause_event.schema.json`.

Example (basic):

```
{"event":"pause","seq":0,"file":"C:/path/prog.el","line":2,"function":"<module>","reason":"breakpoint","condition":null,"watches":[{"expr":"i","value":1}]}
```

Verbose example (extra fields):

```
{"event":"pause","seq":3,"file":"...","line":42,"function":"foo","reason":"step","watches":[],
 "frames":[{"function":"foo","line":42,"file":"..."},{"function":"<module>","line":1,"file":"..."}],
 "locals":{"x":123,"y":[1,2,3]}}
```

VM verbose with named locals (when paused inside a function):

```
{"event":"pause","seq":0,"file":"C:/path/prog.el","line":3,"function":"add","reason":"breakpoint","engine":"vm","schema_version":1,
 "frames":[{"function":"<module>","line":0,"file":"C:/path/prog.el"},{"function":"add","line":0,"file":""}],
 "locals":{"a":2,"b":3},
 "locals_meta":{"names":true,"includes_upvalues":false,"scope":"function"}}
```

Notes for VM:
- Named locals/upvalues are included only when paused in a function frame and `--debug-json-names` is provided with `--debug-json-verbose`.
- Module-level frames still use a compact `{"slots": "[...]"}` fallback.
 - When names are provided, a lightweight `locals_meta` hint is included to indicate presence of names, whether upvalues are included, and the scope type (function/module). This field is informational and optional for forward compatibility.
 - Dynamic breakpoint commands in non-interactive JSON mode are supported via `--debug-commands "b :LINE; ..."`; the CLI also pre-applies `b` specs before run so they take effect at the first pause.

Closure example with upvalues (excerpt):

```
{"event":"pause","function":"inner","reason":"breakpoint","engine":"vm","schema_version":1,
 "frames":[{"function":"<module>","file":"..."},{"function":"inner","file":"..."}],
 "locals":{"x":5,"y":10},
 "locals_meta":{"names":true,"includes_upvalues":true,"scope":"function"}}
```

Notes:
- In JSON mode the interactive prompt is suppressed; if no scripted commands are provided via `--debug-commands`, the debugger auto-continues after emitting the pause event.
- Program stdout is not mixed with JSON; events are written to stderr.
 - Optional tee: add `--debug-json-out path\to\events.jsonl` to also write the same JSONL events to a file while keeping stderr emission. Useful for archiving or post-processing.
- Optional path normalization: add `--debug-json-paths posix` to normalize file paths with forward slashes in JSON (stable across OS). Default is native OS paths. You can also set `EL_DEBUG_JSON_PATHS=posix` as a fallback when the flag is not provided.
- Values in `locals` and `watches[].value` are serialized with Python's `json.dumps`; some complex runtime objects may appear as generic objects.
 - VM specifics: The VM evaluates conditional breakpoint expressions and watch expressions at pause time using the interpreter's evaluator. On breakpoint conditions, if evaluation fails, the pause still occurs and `condition_error` is included alongside `condition`. Watches include either `value` or `error` per expression, similar to the interpreter.
 - Metadata: pause events include `engine` (`interp`|`vm`) and a `schema_version` (integer) to help downstream tools version their parsers.
 - Breakpoint listing: You can request a breakpoint listing via `bl` in `--debug-commands`. In JSON mode, the next pause event will include a `breakpoints` array with objects `{index, file, line, condition}`; in text mode a readable list is printed.
 - Deletion semantics: if the triggering breakpoint is deleted explicitly via `bd N` before emission, the VM suppresses that pause event. A blanket `bc` (clear all) does not suppress the already-triggered pause.
 - Non-tty behavior (text mode): when stdin or stderr are not TTYs (e.g., under test runners), the VM text-mode debugger defaults to `continue` without prompting to avoid blocking. Use JSON mode with `--debug-commands` for non-interactive control.

## Quick examples

- Basic JSON mode (interpreter or VM):

	```powershell
	el run --debug --debug-json examples\hello.el
	```

- Verbose frames/locals:

	```powershell
	el run --debug --debug-json --debug-json-verbose examples\hello.el
	```

- VM with named locals/upvalues in function scope:

	```powershell
	el run --engine vm --debug --debug-json --debug-json-verbose --debug-json-names examples\arith.el
	```

- Tee JSON to file while still emitting to stderr:

	```powershell
	el run --engine vm --debug --debug-json --debug-json-verbose --debug-json-out dbg.jsonl examples\loop.el

	el run --engine vm --debug --debug-json --debug-json-verbose --debug-json-paths posix examples\loop.el
	```

- Dynamic breakpoint in JSON mode (non-interactive):

	```powershell
	el run --engine vm --debug --debug-json --debug-json-verbose \
				 --debug-commands "b :10?i>3; c" examples\loop.el
	```

- Load scripted commands from a file (merges with inline commands):

	```powershell
	el run --engine vm --debug --debug-json --debug-commands-file .\.dbgcmds.txt examples\prog.el
	```

  See also the example at `docs/examples/debugger_commands.cmds` used in the general debugger guide.

Example outputs:

- Basic pause (interpreter): `docs/examples/debugger_pause_basic.json`
- VM with named locals/upvalues: `docs/examples/debugger_pause_vm_named.json`
- Closure with upvalues (VM): `docs/examples/debugger_pause_vm_closure_upvalues.json`
- Breakpoint listing via bl (JSON mode): `docs/examples/debugger_pause_with_breakpoints.json`

## Schema versioning

- The `schema_version` field is included with every pause event. It starts at 1.
- Changes are additive when possible. New optional fields may appear without a major version bump.
- If a breaking change is required, `schema_version` will be incremented and documented here.
- Consumers should: (1) gate on `engine` and `schema_version`, (2) ignore unknown fields, and (3) treat optional fields as absent-by-default.

Compatibility guidelines

- Gate on `engine` and `schema_version`.
- Ignore unknown fields (additive evolution).
- Treat optional fields as absent-by-default.
- Prefer feature checks over strict field lists (for example, check for `locals_meta` before reading it).

## jq cookbook (quick filters)

Handy jq one-liners for working with pause events written to stderr or a tee file via `--debug-json-out`.

- Show only breakpoint pauses:

```bash
jq -c 'select(.event=="pause" and .reason=="breakpoint")'
```

- List files and lines for all pauses:

```bash
jq -r 'select(.event=="pause") | "\(.file):\(.line) – \(.reason)"'
```

- Top frame function at each pause (verbose mode):

```bash
jq -r 'select(.event=="pause" and .frames) | .frames[0].function'
```

- Extract named locals (VM + --debug-json-verbose --debug-json-names):

```bash
jq -c 'select(.event=="pause" and .locals and .locals_meta.names==true) | .locals'
```

- Watches with either value or error:

```bash
jq -c 'select(.event=="pause" and .watches) | .watches[] | {expr, value, error}'
```

Tip on Windows PowerShell: prefer `--debug-json-out` to write events to a file, then run `jq` on that file.
