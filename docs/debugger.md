# EL Debugger (MVP)

This experimental debugger works in interpreter mode and lets you set breakpoints and step through code.

Flags (el run):
  - --debug: enable the debugger and pause at the first statement
  - --break: add breakpoint(s). Use file:line or :line (current file). Append `?COND` for conditional breaks.
            Repeatable; multiple values can be comma/semicolon separated.
            Examples: `main.el:10`, `:5?i>10`.
  - --debug-commands: feed non-interactive commands separated by ; or , (e.g., `c;n;s;c`).
                      For commands that include spaces (like `p a + b`), keep them as a single chunk between separators.

Commands at the prompt (stderr):
 - c / cont / continue: resume until next breakpoint (alias: r)
- n / next: step over (continue within the current frame)
- s / step: step into the next statement
- bt / where / stack: show a simple backtrace
- l / list: print a short source excerpt around the current line
- p <expr>: evaluate and print an expression in the current context
- w <expr>: add a persistent watch (evaluated on each pause)
 - wl: list watches
 - wd N: delete a watch by index (1-based)
 - wc: clear all watches
 - b <spec>: add a breakpoint (same syntax as --break). Examples: `b :10`, `b main.el:20?i>3`
 - bl: list breakpoints with indices
 - bd N: delete breakpoint by index (1-based)
 - bc: clear all breakpoints
 - help: show a concise help message

Examples

```powershell
# Pause at line 5 and continue
el run --debug --break :5 myprog.el

# Set a specific file breakpoint and step twice via commands, then continue
el run --debug --break src\mod.el:12 --debug-commands "s;s;c" myprog.el

# Conditional breakpoint with a quick watch and print
el run --debug --break :10?i>3 --debug-commands "w i; c" myprog.el
```

Notes
- The debugger is text-based and interacts via stderr (prompts) and stdin (commands).
- It’s intentionally minimal; features will expand alongside the roadmap.
- VM mode: both interactive and non-interactive flows are supported. Use `--engine vm` to debug programs on the VM. In text mode (no `--debug-json`), an interactive prompt is available with the same commands; in JSON mode, use `--debug-commands` to drive execution and optionally add `--debug-json-verbose` for frames/locals. The VM evaluates conditional breakpoints and watch expressions at pause time; if a condition raises during evaluation, the pause still occurs and a `condition_error` is included in the JSON event.
 - Non-tty behavior (VM text mode): when stdin/stderr aren’t TTYs (e.g., subprocess runs with captured I/O), the debugger avoids prompting and defaults to `continue` so automated runs don’t hang. Provide `--debug-commands` for deterministic control.
 - Emission after deletion (JSON mode): if a `bd N` deletes the breakpoint that triggered a pause, that pause is suppressed; `bc` (clear all) does not suppress an already-triggered pause.

## Non-interactive tips (CI/headless)

When running under CI or any non-interactive environment, prefer the JSON mode and feed commands explicitly so runs are deterministic:

- Optional (VM + JSON mode): add `--debug-commands-wait` to wait for a line from stdin before each pause resumes. To avoid hangs in CI,
  this only waits when both stdin and stderr are TTYs; otherwise it behaves as normal JSON mode.

Example using a commands file:

```powershell
el run --engine vm --debug --debug-json \
  --debug-commands-file docs\examples\debugger_commands.cmds \
  examples\loop.el
```

The example file at `docs/examples/debugger_commands.cmds` contains a single line of semicolon-separated commands, e.g.:

```
b :2; n; bl; c
```

## Debugger quick reference

| Command | Description | Interp (text) | VM (text) | JSON mode |
|---|---|---|---|---|
| c / cont / continue (alias: r) | Continue until next pause | Yes | Yes | Use `--debug-commands` |
| n / next | Step over | Yes | Yes | Use `--debug-commands` |
| s / step | Step into | Yes | Yes | Use `--debug-commands` |
| bt / where / stack | Show backtrace | Yes | Yes | Use `--debug-commands` (text output) |
| l / list | Source excerpt around current line | Yes | Yes | Use `--debug-commands` (text output) |
| p <expr> | Evaluate and print expression in current scope | Yes | Yes | Use `--debug-commands` (text output) |
| w <expr> | Add a persistent watch | Yes | Yes | Add via `--debug-commands`; values appear in JSON watches |
| wl | List watches | Yes | Yes | Use `--debug-commands` (text output) |
| wd N | Delete watch N (1-based) | Yes | Yes | Use `--debug-commands` (no JSON) |
| wc | Clear all watches | Yes | Yes | Use `--debug-commands` (no JSON) |
| b <spec> | Add a breakpoint (`file:line` or `:line`, optional `?COND`) | Yes | Yes | Add via `--debug-commands` |
| bl | List breakpoints | Yes | Yes | Includes `breakpoints` array in next pause event |
| bd N | Delete breakpoint N | Yes | Yes | Use `--debug-commands` |
| bc | Clear all breakpoints | Yes | Yes | Use `--debug-commands` |
| help | Show help | Yes | Yes | Use `--debug-commands` (text output) |

Tips
- In JSON mode the prompt is suppressed; one JSON object is emitted per pause. If no commands are queued, execution auto-continues after the event.
- In VM JSON mode, `w` expressions are evaluated at pause-time; each watch includes either a `value` or an `error` field. Conditional breakpoints include `condition` and may include `condition_error` if evaluation fails.
- Breakpoints must align with executable lines. Some lines (e.g., a `def` line) may not map to an instruction location in the VM; set the breakpoint on the first statement inside the function body. To discover precise locations, run with `--disasm --disasm-loc show` and use the `@(<line>,<col>)` locations to pick a valid `:line`.

VM examples

```powershell
# Pause at line 2 in VM engine and interact in text mode
el run --engine vm --debug --break :2 examples\loop.el

# Emit JSON event then continue (non-interactive)
el run --engine vm --debug --break :2 --debug-json --debug-commands "c" examples\loop.el

# Step-over twice in VM and continue
el run --engine vm --debug --debug-commands "n;n;c" examples\prog.el

# Verbose JSON with frames and locals
el run --engine vm --debug --break :10 --debug-json --debug-json-verbose --debug-commands "c" examples\prog.el

# Verbose JSON with named locals and upvalues (VM only)
el run --engine vm --debug --break :10 --debug-json --debug-json-verbose --debug-json-names --debug-commands "c" examples\prog.el
```


Listing breakpoints in VM mode

- Use `--debug-commands "bl; c"` to request a listing at the next pause.
- In JSON mode, the pause event will include a `breakpoints` array with objects `{index, file, line, condition}`.
- In text mode (no `--debug-json`), a short list is printed to stderr.


Add `--debug-json` to emit one JSON object per pause (JSONL) to stderr. This is useful for tooling/IDE integration. The non-interactive debugger in VM mode supports this feature.

Example event (interpreter):

```
{"event":"pause","seq":0,"file":"/abs/path/file.el","line":12,"function":"<module>","reason":"breakpoint","condition":"i>3","watches":[{"expr":"i","value":4}]}

Example event (VM — evaluated watches):

{"event":"pause","seq":0,"file":"/abs/path/file.el","line":12,"function":"<module>","reason":"breakpoint","condition":"i>3","watches":[{"expr":"i","value":4}]}
```
  - Add `--debug-json-verbose` to include stack frames and current locals. See `docs/debugger-json.md` and `docs/schemas/debugger_pause_event.schema.json`.

Notes:
- In JSON mode, the interactive prompt is suppressed; one JSON object is written to stderr per pause.
- If no scripted commands are provided via `--debug-commands`, the debugger auto-continues after emitting the pause event.
