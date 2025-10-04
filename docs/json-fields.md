# CLI JSON outputs: field guide

This cheat sheet summarizes the JSON structures emitted by the CLI and points to the full schemas.

Schemas (Draft-07) live under `docs/schemas/`:
- Lint diagnostics: docs/schemas/lint-output.schema.json
- Formatter report: docs/schemas/formatter-report.schema.json
- Suppressions explainer: docs/schemas/suppressions-explainer.schema.json

## Lint (diagnostics array)

Shape when using `el lint --format=json` without summary:

- diagnostics: array of objects with fields
  - filename: string
  - line: integer (1-based)
  - level: "error" | "warning"
  - code: string (e.g., "L3026")
  - message: string

When `--json-summary` is supplied, output becomes an object with:
- diagnostics: array (as above)
- summary: object with
  - by_level: { error: int, warning: int }
  - by_code: { [rule]: int }
  - by_file: { [filename]: { error: int, warning: int, total: int } }
  - total: int

When `--json-summary-only` is used, only `summary` (above) is emitted.

See: docs/schemas/lint-output.schema.json

## Formatter report

When running `el fmt --format=json` across files, the CLI emits:
- files: array of objects
  - file: string
  - changed: boolean
  - written: boolean
  - diff?: string (present only when `--diff` and file changed)
  - output?: string (present when formatting stdin with `--stdin`)
- summary: object
  - scanned: int
  - changed: int
  - written: int

See: docs/schemas/formatter-report.schema.json

## Suppressions explainer

When running `el lint --format=json --explain-suppressions`, the CLI emits an object mapping file labels to details:
- [fileLabel]: object
  - file_disable: string[]
  - disable: { [line: string]: string[] }  // inline suppressions
  - disable_next: { [line: string]: string[] }
  - disable_next_effective: { [line: string]: string[] }

Line keys are strings to preserve exact mapping after adding offsets for leading blanks.
Use `--effective-mode=code|physical` to select how `disable_next_effective` is computed.

See: docs/schemas/suppressions-explainer.schema.json

## Validation tip

You can validate the CLI outputs with any Draft-07 validator. Example with `ajv`:

```powershell
ajv validate -s docs/schemas/lint-output.schema.json -d lint.json
ajv validate -s docs/schemas/formatter-report.schema.json -d fmt-report.json
ajv validate -s docs/schemas/suppressions-explainer.schema.json -d suppressions.json
```