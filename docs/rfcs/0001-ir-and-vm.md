# RFC 0001: EL Intermediate Representation (IR) and Virtual Machine (VM)

Status: Draft
Author: EL Authors
Target: 0.3.0 (experimental)

## Summary
Introduce a bytecode-like Intermediate Representation (IR) and a small Virtual Machine (VM) for EL. The goal is to improve performance, enable better tooling (debugger, profiler), and provide a stable execution target across optimizations.

## Motivation
- Tree-walk interpreter is simple but slow for larger programs.
- Optimizer and linter could emit richer data if we have an explicit IR.
- Debugging and stepping are easier with an instruction stream and locations.
- Future: JIT experiments or cross-target backends need an IR.

## Goals
- Deterministic, stable bytecode format with versioning.
- Straight-line plus structured control flow (jumps, labels).
- First-class constants pool, locals, upvalues (for closures) later.
- Source mapping for each instruction (line/column).
- Minimal but complete instructions for v0: CONST, LOAD, STORE, ADD, SUB, MUL, DIV, JUMP, JUMP_IF_FALSE, RETURN, POP.

Non-goals (initial):
- Full optimizer passes on IR (beyond trivial peepholes).
- Exceptions and generators in v0 (will be mapped to future opcodes).
- Async/await and threads.

## Design
- Bytecode chunk per function/module: header (version), constants[], names[], code[] of (opcode, operands), debug info.
- Operand encoding: small ints for local indices and constant indices; labels resolved to pc offsets.
- VM is stack-based with fixed stack and call frames; registers considered later.
- Errors include program counter and source location.

## Instruction Set v0
- CONST const_index -> push constant
- LOAD local_index -> push local
- STORE local_index -> pop -> set local
- ADD/SUB/MUL/DIV -> binary ops
- POP -> pop top
- JUMP target_pc -> unconditional branch
- JUMP_IF_FALSE target_pc -> branch if falsy(top); POP consumed
- RETURN -> return top (or None if empty)

## Source Mapping
Each instruction carries (line, col) for the originating AST node; VM keeps last location for error reporting and debugger hooks.

## Compiler
- New module `el/ir.py` defines IR dataclasses and an assembler.
- New module `el/vm.py` executes bytecode chunks.
- A thin compiler from a small AST subset to IR: literals, name load/store, binary ops, if/else, return.

## Testing Strategy
- Golden tests for assemble/disassemble roundtrip.
- VM execution tests: constants, arithmetic, branches, returns, simple functions.
- Interpreter and VM should agree on results for supported subset.

## Migration
- Keep interpreter as reference; add a CLI flag `--engine=[interp|vm]` default interp.
- As coverage grows, flip default when mature and benchmarks are stable.

## Open Questions
- Upvalues and closures capturing strategy.
- Exceptions mapping and try/except opcodes.
- Interop with existing builtins and call conventions.

## Alternatives
- Direct CPS transform and evaluation.
- Transpile to Python bytecode (limited portability and safety).

## Appendix: Example
```
fun add(a, b) {
  return a + b
}
```
IR sketch:
- LOAD 0 (a)
- LOAD 1 (b)
- ADD
- RETURN
