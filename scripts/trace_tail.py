from __future__ import annotations

# Thin wrapper that delegates to the library module so import paths and tests
# only have one implementation to maintain.

from el.scripts.trace_tail import main

if __name__ == '__main__':
    raise SystemExit(main())
