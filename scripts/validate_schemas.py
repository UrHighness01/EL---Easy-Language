from __future__ import annotations

import json
from pathlib import Path

try:
    import jsonschema  # type: ignore
except Exception:  # pragma: no cover
    raise SystemExit("jsonschema is required: pip install jsonschema")


def validate_one(data_path: Path, schema_path: Path) -> None:
    data = json.loads(data_path.read_text(encoding="utf-8"))
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=data, schema=schema)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    schemas = root / "docs" / "schemas"
    examples = root / "docs" / "examples"
    pairs = [
        (examples / "lint.json", schemas / "lint-output.schema.json"),
        (examples / "fmt-report.json", schemas / "formatter-report.schema.json"),
        (examples / "suppressions.json", schemas / "suppressions-explainer.schema.json"),
        # Trace tooling examples
        (examples / "trace_grep_aggregated.json", schemas / "trace-grep-aggregated.schema.json"),
        (examples / "trace_stats_summary.json", schemas / "trace-stats.schema.json"),
        (examples / "trace_tail_snapshot.json", schemas / "trace-tail-snapshot.schema.json"),
    (examples / "trace_vm_record.json", schemas / "trace-vm.schema.json"),
    ]
    for data_path, schema_path in pairs:
        if not data_path.exists():
            print(f"Skip: example missing: {data_path}")
            continue
        if not schema_path.exists():
            print(f"Skip: schema missing: {schema_path}")
            continue
        print(f"Validating {data_path.name} against {schema_path.name} ...", end=" ")
        validate_one(data_path, schema_path)
        print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
