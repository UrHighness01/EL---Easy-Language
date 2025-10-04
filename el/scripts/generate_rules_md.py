"""
Generate a Markdown rules reference from the linter at runtime.

Usage:
  python -m el.scripts.generate_rules_md > docs/rules.md
"""
from __future__ import annotations

from textwrap import indent


def main() -> None:
    try:
        from el.linter import get_rule_reference
    except Exception as exc:  # pragma: no cover
        raise SystemExit(f"Failed to import linter: {exc}")

    rows = get_rule_reference()

    out_lines: list[str] = []
    out_lines.append("# Lint Rules Reference (generated)\n")
    out_lines.append("This file is generated from the linter's built-in rule metadata. Do not edit by hand.\n")
    out_lines.append("\n")
    out_lines.append("| Code | Default | Fixable | Description |\n")
    out_lines.append("|------|---------|---------|-------------|\n")

    for r in rows:
        code = r.get('code', '')
        default = r.get('default_level', '')
        fixable = 'yes' if r.get('auto_fix') else 'no'
        desc = r.get('description', '').replace('\n', ' ')
        out_lines.append(f"| {code} | {default} | {fixable} | {desc} |\n")

    # Optional per-rule hints/examples
    any_hints = any(bool(r.get('hint') or r.get('example')) for r in rows)
    if any_hints:
        out_lines.append("\n## Hints and examples\n\n")
        for r in rows:
            hint = (r.get('hint') or '').strip()
            ex = (r.get('example') or '').rstrip()
            if not hint and not ex:
                continue
            out_lines.append(f"### {r.get('code')}\n\n")
            if hint:
                out_lines.append(hint + "\n\n")
            if ex:
                out_lines.append("Example:\n\n")
                out_lines.append("```el\n")
                out_lines.append(ex + "\n")
                out_lines.append("```\n\n")

    # Append a short appendix listing available fix macros for convenience
    out_lines.append("\n## Fix macros\n\n")
    out_lines.append("These convenience aliases can be used with `--fix-rules` and in `el.toml` under `[lint].fix_rules`.\n\n")
    out_lines.append("- @empty-branches -> L3033, L3034, L3035, L3036, L3037 — Remove empty else/elif/except/try-else/finally blocks (safely).\n")
    out_lines.append("- @redundant-parens -> L3026, L3027, L3028, L3029, L3030, L3031 — Remove redundant parentheses in trivial headers and statements.\n")
    out_lines.append("- @style-basics -> L3020, L3023, L3025, L3032 — Safe style fixes: redundant bool compare, useless literal expr, double negation, redundant pass.\n")
    out_lines.append("- @all-parens-and-branches -> L3026, L3027, L3028, L3029, L3030, L3031, L3033, L3034, L3035, L3036, L3037 — Combine redundant-parens and empty-branches.\n")
    out_lines.append("- @safe-default-fixes -> L2006, L3020, L3024, L3021, L3023, L3022, L3025, L3026, L3027, L3028, L3029, L3030, L3031, L3032, L3033, L3034, L3035, L3036, L3037 — Default safe fixes used by --fix.\n")

    print(''.join(out_lines), end='')


if __name__ == "__main__":  # pragma: no cover
    main()
