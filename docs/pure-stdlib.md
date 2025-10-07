# Pure Standard Library Overlay (Phase 2)

This document explains how to opt into the pure EL standard library overlay and the current status of modules.

## Overview

The EL runtime supports an optional overlay at `el/pure_stdlib/` that provides pure EL implementations of selected standard library modules. By default, EL uses the FFI-backed stdlib for completeness and performance. You can opt into the pure implementations globally or per module.

- Default: FFI stdlib (backed by Python) — no flags required
- Opt-in: Pure stdlib overlay — use environment flags to prefer `el/pure_stdlib/`

## Flags

- Global: prefer pure overlays for all available modules
  - `EL_PURE_STDLIB=1`
- Per-module: prefer pure overlay for a specific top-level module
  - `EL_PURE_STD_<MODULE>=1` (e.g., `EL_PURE_STD_MATH=1`)

Truthy values include: `1`, `true`, `True`, `yes`, `on`.

## Current coverage

- `math` (subset):
  - Constants: `PI`, `E`, `TAU`
  - Functions: `gcd`, `lcm`, `clamp`, `isclose` (finite values), `fsum` (simple), `factorial`, `perm`, `comb`

Examples and demos:
- `examples/pure_math_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_MATH=1`

## Parity and safety

- The overlay is opt-in, so default behavior remains unchanged.
- We’ll expand coverage iteratively, prioritizing deterministic, portable behavior.
- Where exact parity is expected, we’ll add comparison helpers/scripts to validate results versus the FFI stdlib.

## Roadmap

1) Expand `math` coverage with additional safe helpers and accuracy improvements.
2) Introduce EL-level wrappers for higher-level `fs` helpers; keep low-level IO via builtins.
3) Implement a pragmatic `regex` subset; fall back to FFI for advanced features.
4) Add deterministic `datetime` helpers (leap year, days-in-month, simple formatting/parsing).
5) Graduate `http` by implementing EL-level sessions/headers/redirects atop low-level primitives.

See the top-level README roadmap for status updates.
