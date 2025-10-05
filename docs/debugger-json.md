# Debugger JSON events

EL can emit machine-readable JSONL pause events when the debugger is enabled with `--debug-json`.
This applies to both the interpreter and the VM. In JSON mode, events are emitted to stderr and you control execution with `--debug-commands`.
In text mode (no `--debug-json`), both engines provide an interactive prompt.
Each pause prints exactly one JSON object to stderr, one per line.

- Basic mode: `--debug-json` prints core fields only.
- Verbose mode: add `--debug-json-verbose` to include stack frames and current locals.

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

Notes:
- In JSON mode the interactive prompt is suppressed; if no scripted commands are provided via `--debug-commands`, the debugger auto-continues after emitting the pause event.
- Program stdout is not mixed with JSON; events are written to stderr.
- Values in `locals` and `watches[].value` are serialized with Python's `json.dumps`; some complex runtime objects may appear as generic objects.
 - VM specifics: The VM evaluates conditional breakpoint expressions and watch expressions at pause time using the interpreter's evaluator. On breakpoint conditions, if evaluation fails, the pause still occurs and `condition_error` is included alongside `condition`. Watches include either `value` or `error` per expression, similar to the interpreter.
 - Metadata: pause events include `engine` (`interp`|`vm`) and a `schema_version` (integer) to help downstream tools version their parsers.
 - Breakpoint listing: You can request a breakpoint listing via `bl` in `--debug-commands`. In JSON mode, the next pause event will include a `breakpoints` array with objects `{index, file, line, condition}`; in text mode a readable list is printed.

## Schema versioning

- The `schema_version` field is included with every pause event. It starts at 1.
- Changes are additive when possible. New optional fields may appear without a major version bump.
- If a breaking change is required, `schema_version` will be incremented and documented here.
- Consumers should: (1) gate on `engine` and `schema_version`, (2) ignore unknown fields, and (3) treat optional fields as absent-by-default.
