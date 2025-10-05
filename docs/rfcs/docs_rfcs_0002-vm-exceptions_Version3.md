# RFC 0002: Structured Exceptions in the VM

Status: Draft
Target: 0.3.x (experimental)

## Summary
Add structured exception support in the IR/VM to faithfully execute `try/except[/else][/finally]`, `raise`, `re-raise`, and `with` semantics. This enables performance parity for exception-heavy code, better tracing/profiling, and debugger hooks.

## Goals
- Map EL’s exception constructs to explicit IR instructions.
- Preserve semantics of typed handlers, re-raise, and finally sections.
- Keep a small, readable opcode set.

## Instruction set (proposed)
- `PUSH_TRY label_except, label_finally`
  - Pushes a handler record with destinations for except/finally.
- `POP_TRY`
  - Pops the most recent handler.
- `RAISE`                        # raise expr (top of stack)
- `RERAISE`                      # re-raise current exception in an except block
- `ENTER_WITH`                   # assumes value on stack; calls __enter__(), pushes result
- `EXIT_WITH suppress_flag`      # calls __exit__(exc); may swallow exceptions based on return

Notes
- Alternative naming: `SETUP_TRY`/`END_TRY`. Keep consistent with existing disasm style.
- Handlers carry source locations for trace and error reporting.

## Compiler mapping (sketch)
- try/except[/else][/finally]
  - emit `PUSH_TRY L_except L_finally`
  - compile try-body
  - `JUMP L_after`
  - `L_except`: compile handler dispatch (type checks), handler bodies
  - optional else body runs only when no exception
  - `L_finally`: compile finally body; ensure it runs on both normal and exceptional exits
  - `L_after`: `POP_TRY`

- raise expr
  - compile expr -> stack
  - `RAISE`

- bare re-raise
  - `RERAISE` (valid only in except context)

- with Manager() as x
  - compile manager expr -> stack
  - `ENTER_WITH` -> pushes enter_result
  - bind `x` to enter_result
  - body …
  - `EXIT_WITH suppress_flag=false` (set true only when semantics require implicit suppression)

## Stack discipline
- `RAISE`/`RERAISE` unwind to the nearest `PUSH_TRY`; VM jumps to the handler label and populates an implicit exception register for `except` matching and `__exit__`.
- `EXIT_WITH` calls `__exit__(exc)` with Python-like semantics; truthy return suppresses the exception.

## Tracing/disasm
- Disassembler prints handler labels and try-depth.
- Trace records include fields: try_depth, last_exception (optional), and with-depth.

## Testing
- Golden IR for try/except/else/finally and re-raise.
- Uncaught exceptions propagate with accurate source locations.
- `with` suppression behavior parity with interpreter.

## Open questions
- Exact shape of handler records (pc, labels, try-depth) and exposure in trace JSON.
- Interactions with closure frames during unwinds.