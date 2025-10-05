# Profiling the VM

The experimental VM includes a minimal opcode profiler that counts how many times each opcode executes. Use it to spot hot operations and guide optimizer work.

## Usage

```powershell
# Text summary
el run --engine vm --profile-vm examples\arith.el

# JSON summary (machine-readable)
el run --engine vm --profile-vm --profile-vm-json examples\arith.el
```

Example text output:

```
; VM profile: instruction counts (total=123)
;  CONST              45   36.6%
;  ADD                20   16.3%
;  STORE               8    6.5%
;  RETURN              4    3.3%
... (sorted by descending count)
```

Example JSON output:

```json
{
  "total": 123,
  "ops": [
    { "op": "CONST", "count": 45, "pct": 36.6 },
    { "op": "ADD",   "count": 20, "pct": 16.3 }
  ]
}
```

Notes
- Overhead is minimal but non-zero; only enable when needed.
- Counts are helpful for guiding peephole rules and JIT/inliner ideas.
- The profiler does not change program behavior.

## Export formats

You can export the profile to external viewers:

```powershell
# Speedscope JSON (https://www.speedscope.app/)
el run --engine vm --profile-vm --profile-vm-export speedscope --profile-vm-export-out profile.speedscope.json examples\arith.el

# Chrome Trace Events JSON (load in chrome://tracing or Perfetto)
el run --engine vm --profile-vm --profile-vm-export chrome --profile-vm-export-out trace.chrome.json examples\arith.el
```

These exports represent opcode distribution, not wall-clock time. The Chrome export lays out one completed event per opcode with duration proportional to its count.

## Configuration defaults

You can enable and customize profiling via el.toml:

```toml
[profile]
enable = true      # turn on profiling by default (vm engine)
json = true        # emit JSON instead of text
top = 10           # show top N opcodes
categories = false # include category breakdown
out = "profile.txt"   # write summary to a file
export = "speedscope" # or "chrome"
export_out = "profile.speedscope.json"
```
