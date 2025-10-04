from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import jsonschema  # type: ignore
except Exception:  # pragma: no cover
    raise SystemExit("jsonschema is required: pip install jsonschema")


def run_cli_json(args: list[str]) -> dict | list:
    cmd = [sys.executable, "-m", "el.cli", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode not in (0, 1):
        # For lint, nonzero is okay; but if it's something else, still try parsing
        pass
    out = res.stdout.strip()
    try:
        return json.loads(out) if out else {}
    except Exception as e:
        print("CLI output was not valid JSON:\n", out)
        raise


def validate_json(data: object, schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    schemas = root / "docs" / "schemas"

    # 1) Lint JSON with summary on a sample file
    sample = root / "examples" / "hello.el"
    lint_json = run_cli_json(["lint", "--format=json", "--json-summary", str(sample)])
    validate_json(lint_json, schemas / "lint-output.schema.json")
    print("lint JSON (with summary): OK")

    # 2) Formatter report JSON on a sample file
    fmt_json = run_cli_json(["fmt", "--format=json", str(sample)])
    validate_json(fmt_json, schemas / "formatter-report.schema.json")
    print("formatter report JSON: OK")

    # 3) Suppressions explainer JSON on a synthetic file with directives
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "suppressions_sample.el"
        tmp.write_text(
            (
                "# ellint: file-disable=L3027,L3031\n"
                "# ellint: disable-next=L3026\n"
                "# just a comment on the immediate next line (should be skipped in code mode)\n\n"
                "if (a):\n    pass\n"
            ),
            encoding="utf-8",
        )
        sup_json = run_cli_json(["lint", "--format=json", "--explain-suppressions", str(tmp)])
        validate_json(sup_json, schemas / "suppressions-explainer.schema.json")
    print("suppressions explainer JSON: OK")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
