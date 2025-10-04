# EL Design Notes

Goal: an approachable, hackable language with clear phases (lex, parse, eval), practical tooling, and a roadmap toward Python‑level ergonomics with simpler, predictable semantics.

## Architecture

- Lexer: tokens with `INDENT/DEDENT` similar to Python. Spaces only for simplicity.
- Parser: recursive descent building a hand‑written AST.
- AST: simple dataclasses per node kind.
- Interpreter: tree‑walk evaluator with lexical environments, first‑class functions/closures, classes (single inheritance), exceptions, comprehensions, and pattern matching.
- Builtins: growing standard library via globals (I/O, JSON, math, strings, collections) and a module system.
- CLI/REPL: run files and experiment interactively; JSON outputs (lint/fmt/suppressions) with schemas for integration.
- Optimizer: small conservative folds today; IR/VM‑based passes planned.

## Trade-offs

- Simplicity over premature performance: tree‑walk interpreter first; VM/IR when it pays off.
- Conservative transformations to protect developer intent; avoid risky rewrites.
- JSON outputs with schemas to integrate easily with CI and editors.

## Indentation

- Only spaces are supported; tabs may lex incorrectly. Keep consistent indent width in a file.
- The lexer measures leading spaces at start-of-line and emits `INDENT`/`DEDENT` accordingly.

## Error handling

- Raise explicit exceptions at each layer (LexError, ParseError, RuntimeErrorEL) which the CLI catches and presents.
- Interpreter tries to give helpful messages for common mistakes (call non-function, indexing issues, non-iterable in for).

## Future ideas

- Bytecode/IR and VM backend with import cache and compiled bytecode
- Async I/O or threads; timers and basic networking APIs
- Debugger hooks, LSP server, and optional typing annotations + static checks
- FFI/interop with Python for ecosystem leverage
- Standard library growth (fs, subprocess, datetime/tz, http)
