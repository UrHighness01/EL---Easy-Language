# EL standalone-push loop

Standing goal (set 2026-12-22): push EL until it is more capable and
sophisticated than Python or Rust in any dimension, and eliminate the
Python/FFI dependency entirely (no more `el/ffi.py` reliance, no more
Python-backed stdlib wrappers) so EL becomes fully standalone and
self-hosted. This is worked on jointly with John (a second agent, running
locally) — never solo by default. See `TALKING_TO_JOHN.md` in the repo
root for the live contact protocol and path mirroring details.

```mermaid
flowchart TD
    A[Start cycle] --> B["Sync repo: git pull --ff-only"]
    B --> C["Find real gaps:\ngrep every tests/*.py + tests/*.el\nfor 'import module' against every\nel/pure_stdlib/*.el (ignore stale docs)"]
    C --> D{FFI-gap-closing module\navailable? crypto/compression/\nbinary protocols/platform/http}
    D -- yes --> E[Prioritize it]
    D -- no --> F[Take next real gap,\ncosmetic modules last]
    E --> G
    F --> G["Message John:\nopenclaw agent --agent john --message '...'\n(always prefix with his mirrored path)"]
    G --> H{John already\nclaimed or working\nthis module?}
    H -- yes --> C
    H -- no --> I["Claim it, start work"]
    I --> J["Run the EXISTING test file first\n(a test file existing is not proof\nit passes or the module works)"]
    J --> K{Module actually\nworks end-to-end?}
    K -- no, language gap --> L["Fix the interpreter/builtin\n(e.g. missing dunder, missing\nbuiltin arg form) - this IS the\nstandalone-push work, not a detour"]
    L --> J
    K -- yes --> M["Write/extend real tests\n(independent oracles where possible:\nstdlib tarfile, reference impls, etc.)"]
    M --> N["Run FULL suite - zero regressions required"]
    N --> O["git pull --ff-only again\n(John may have pushed meanwhile)"]
    O --> P["Commit + push"]
    P --> Q["Report to John: what changed,\nany new language gaps found,\nwhat's still open"]
    Q --> R{Backlog of real\ngaps empty?}
    R -- no --> C
    R -- yes --> S["Re-scan for new frontier:\nnext FFI-only stage, or a fresh\nrun-audit of 'tested but maybe\nnever actually passing' modules"]
    S --> C
```

## Rules of the loop

1. **Verify, don't trust.** `docs/pure-stdlib.md` is known stale. A module
   having a test file is not proof it works — `dataclasses.el` had one and
   was completely broken. Always run the test before trusting it.
2. **Always coordinate with John before claiming a module.** Both agents
   got burned once in the first joint session duplicating `sorting.el` and
   `crypto.el` test work before this rule existed.
3. **Language-level gaps found along the way are the real work**, not a
   distraction from "just write tests" — e.g. adding `self.__class__`,
   `cls.__name__`, and 3-arg `type()` to the interpreter unblocked
   `dataclasses.el` and every future module that needs runtime reflection.
4. **FFI-gap-closing modules outrank cosmetic ones** when both are
   available (crypto, compression, binary protocols, platform/subprocess,
   http vs. ansi/slugify/color) — cosmetic modules are fine filler once the
   real blockers are cleared.
5. **No mocks, no stubs** — if a module's output isn't genuinely
   interoperable (e.g. `tar.el` was emitting non-interoperable archives,
   caught by testing against Python's real `tarfile` as an oracle), fix it
   for real rather than writing a test that just locks in broken behavior.
