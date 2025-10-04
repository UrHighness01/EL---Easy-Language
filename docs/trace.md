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
 - `--trace-labels`: Include a label hint when the current instruction pointer is a jump/handler target.
 - `--trace-src`: Include source location information (if available) for each instruction.

Example:

```powershell
el run --engine vm --trace --trace-verbose --trace-locals --trace-upvalues --trace-upvalues-names --trace-repr-limit=160 --trace-src examples\closures.el
```

## Tips

- Traces are best for small snippets. For large runs, consider using `--disasm` to inspect the IR first.
- Upvalues are shown for frames created from `FunctionValue`/`Closure` with `upvalue_names`. The trace prints their values in order.
- For readability, disassembly can be configured to use a label legend and truncated reprs (see below).
 - When `--trace-src` is enabled and the compiler included source locations in IR instructions, the trace will append a `loc=@(line:col)` marker per instruction.

## Disassembly helpers

The disassembler has helpful options:

- Show constants table: `--disasm --disasm-consts`
- Color output: `--disasm --disasm-color`
- Append label legend: `--disasm --disasm-legend`
- Truncate long reprs: `--disasm --disasm-repr-limit=120`

You can also configure defaults in `el.toml`:

```toml
[disasm]
legend = true       # append a legend of jump labels
repr_limit = 120    # truncate constant repr() to N chars (omit to disable)
```
