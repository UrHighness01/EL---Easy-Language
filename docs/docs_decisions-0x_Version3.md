# EL 0.x Design Decisions (Locked)

Status: Adopted
Target: 0.x line

This document records ground rules for EL 0.x to keep the language small, teachable, and consistent.

1) Implicit self
- Methods do NOT declare `self`; it is implicitly injected.
- Keep this model for all of 0.x.
- Do not introduce positional-only or keyword-only parameter markers in 0.x.

2) Default arguments evaluated at call time
- Default expressions are evaluated when the function is called.
- Resolution uses Python-like rules:
  - Defaults see the function’s current globals at call time.
  - Closure variables are captured lexically.
- 0.x has no extra guardrails. If needed later, prefer lints over semantics changes.
- Rationale: avoids the “mutable default” trap by design and matches user intuition that defaults reflect the current environment at call time.

3) Class pattern mapping
- Positional patterns map to the constructor (__init__) parameter order.
- Keyword patterns map to attributes by name.
- Treat this mapping as a stable compatibility contract for 0.x.
- Long-term: consider explicit field lists (e.g., Point(x, y)) alongside a data/record spec in 1.x.

4) VM exception model (priority for 0.x runtime maturity)
- Solidify structured try/except/else/finally in the VM early.
- Expand expression features atop a stable exception substrate.
- Keep interpreter as the reference; VM remains opt-in until coverage and confidence increase.