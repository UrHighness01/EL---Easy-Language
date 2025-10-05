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
- c / cont / continue: resume until next breakpoint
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
- VM mode is not yet supported; use the default interpreter engine.


Add `--debug-json` to emit one JSON object per pause (JSONL) to stderr. This is useful for tooling/IDE integration.

Example event:

```
{"event":"pause","seq":0,"file":"/abs/path/file.el","line":12,"function":"<module>","reason":"breakpoint","condition":"i>3","watches":[{"expr":"i","value":4}]}
```
  - Add `--debug-json-verbose` to include stack frames and current locals. See `docs/debugger-json.md` and `docs/schemas/debugger_pause_event.schema.json`.

Notes:
- In JSON mode, the interactive prompt is suppressed; one JSON object is written to stderr per pause.
- If no scripted commands are provided via `--debug-commands`, the debugger auto-continues after emitting the pause event.
