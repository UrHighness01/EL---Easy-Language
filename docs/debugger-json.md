# Debugger JSON events

EL can emit machine-readable JSONL pause events when the debugger is enabled with `--debug-json`.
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
