from __future__ import annotations

from pathlib import Path
from typing import Any, Dict
import sys
import fnmatch
import glob as _glob
import concurrent.futures as _fut

from .linter import lint_source, lint_ast, preprocess_source, compute_suppressions
from .fixer import apply_fixes


def handle_lint(ns, cfg: Dict[str, Any], provided_args: list[str]) -> None:
    if not ns.paths:
        if not ns.list_rules and not ns.explain and not ns.list_fix_macros and not ns.explain_macro and not ns.explain_suppressions:
            print("Usage: el lint [--fail-on=error|warning] <files...>", file=sys.stderr)
            sys.exit(2)

    # Suppressions explanation mode
    if ns.explain_suppressions:
        sup_inputs: list[tuple[str, str]] = []
        if ns.paths and len(ns.paths) == 1 and ns.paths[0] == '-':
            content = sys.stdin.read()
            sup_inputs.append(("<stdin>", content))
        else:
            if not ns.paths:
                print("Usage: el lint --explain-suppressions <files...> | '-' for stdin", file=sys.stderr)
                sys.exit(2)
            lint_ignore: list[str] = []
            li = Path(".ellintignore")
            if li.exists():
                try:
                    for line in li.read_text(encoding="utf-8").splitlines():
                        s = line.strip()
                        if not s or s.startswith('#'):
                            continue
                        lint_ignore.append(s)
                except Exception:
                    pass
            for pat in cfg.get('lint', {}).get('ignore', []) or []:
                if isinstance(pat, str):
                    lint_ignore.append(pat)
            def _ignored(path: Path) -> bool:
                p = path.as_posix()
                import fnmatch as _fnm
                return any(_fnm.fnmatch(p, pat) for pat in lint_ignore)
            files: list[Path] = []
            for spec in ns.paths:
                sp = Path(spec)
                if sp.is_dir():
                    for f in sp.rglob('*.el'):
                        if f.is_file():
                            files.append(f)
                    continue
                matched = [Path(x) for x in _glob.glob(spec, recursive=True)]
                if matched:
                    files.extend([m for m in matched if m.is_file()])
                else:
                    files.append(sp)
            files = [f for f in files if not _ignored(f)]
            for p in sorted(files):
                try:
                    txt = p.read_text(encoding='utf-8')
                except Exception:
                    print(f"Could not read: {p}", file=sys.stderr)
                    continue
                try:
                    label = p.resolve().as_posix()
                except Exception:
                    label = str(p).replace('\\', '/')
                sup_inputs.append((label, txt))
        if ns.format == 'json':
            import json
            sup_summary: dict[str, dict[str, object]] = {}
            from .linter import preprocess_source as _pre, compute_suppressions as _cs
            eff_mode = (ns.effective_mode or cfg.get('lint', {}).get('disable_next_mode') or 'code')
            eff_mode = str(eff_mode).lower()
            if eff_mode not in ('code', 'physical'):
                eff_mode = 'code'
            for label, content in sup_inputs:
                lead_blank = 0
                for ch in content:
                    if ch == '\n':
                        lead_blank += 1
                        continue
                    if ch == '\r':
                        continue
                    break
                clean = _pre(content)
                disable_on_line, disable_next, file_disable = _cs(clean)
                eff: dict[int, list[str]] = {}
                clines = clean.splitlines()
                total = len(clines)
                for nline, codes in (disable_next or {}).items():
                    j = nline + 1
                    if eff_mode == 'physical':
                        if 1 <= j <= total:
                            prev = eff.get(j) or []
                            merged = sorted(set(prev).union(codes))
                            eff[j] = merged
                        continue
                    while j <= total:
                        line = clines[j - 1] if 1 <= j <= total else ""
                        if (line.strip() != "") and (not line.lstrip().startswith('#')):
                            prev = eff.get(j) or []
                            merged = sorted(set(prev).union(codes))
                            eff[j] = merged
                            break
                        j += 1
                disable_on_line_m = {str(int(k) + lead_blank): sorted(list(v)) for k, v in disable_on_line.items()}
                disable_next_m = {str(int(k) + lead_blank): sorted(list(v)) for k, v in disable_next.items()}
                disable_next_eff_m = {str(int(k) + lead_blank): v for k, v in eff.items()}
                sup_summary[label] = {
                    "file_disable": sorted(list(file_disable)),
                    "disable": disable_on_line_m,
                    "disable_next": disable_next_m,
                    "disable_next_effective": disable_next_eff_m,
                }
            print(json.dumps(sup_summary, ensure_ascii=False))
            return
        else:
            from .linter import preprocess_source as _pre, compute_suppressions as _cs
            eff_mode = (ns.effective_mode or cfg.get('lint', {}).get('disable_next_mode') or 'code')
            eff_mode = str(eff_mode).lower()
            if eff_mode not in ('code', 'physical'):
                eff_mode = 'code'
            files_scanned = 0
            files_with_file_disable = 0
            inline_dirs_total = 0
            next_dirs_total = 0
            for label, content in sup_inputs:
                lead_blank = 0
                for ch in content:
                    if ch == '\n':
                        lead_blank += 1
                        continue
                    if ch == '\r':
                        continue
                    break
                clean = _pre(content)
                disable_on_line, disable_next, file_disable = _cs(clean)
                eff: dict[int, list[str]] = {}
                clines = clean.splitlines()
                total = len(clines)
                for nline, codes in (disable_next or {}).items():
                    j = nline + 1
                    if eff_mode == 'physical':
                        if 1 <= j <= total:
                            prev = eff.get(j) or []
                            merged = sorted(set(prev).union(codes))
                            eff[j] = merged
                        continue
                    while j <= total:
                        line = clines[j - 1] if 1 <= j <= total else ""
                        if (line.strip() != "") and (not line.lstrip().startswith('#')):
                            prev = eff.get(j) or []
                            merged = sorted(set(prev).union(codes))
                            eff[j] = merged
                            break
                        j += 1
                files_scanned += 1
                if file_disable:
                    files_with_file_disable += 1
                inline_dirs_total += len(disable_on_line)
                next_dirs_total += len(disable_next)
                print(f"{label}:")
                print(f"  file-disable: {', '.join(sorted(file_disable)) if file_disable else '(none)'}")
                if disable_on_line:
                    print("  disable (inline):")
                    for ln in sorted(disable_on_line.keys()):
                        codes = ', '.join(sorted(disable_on_line[ln]))
                        print(f"    line {ln + lead_blank}: {codes}")
                else:
                    print("  disable (inline): (none)")
                if disable_next:
                    print("  disable-next:")
                    for ln in sorted(disable_next.keys()):
                        codes = ', '.join(sorted(disable_next[ln]))
                        print(f"    line {ln + lead_blank}: {codes}")
                else:
                    print("  disable-next: (none)")
                if eff:
                    print("  disable-next-effective:")
                    for ln in sorted(eff.keys()):
                        codes = ', '.join(eff[ln])
                        print(f"    line {ln + lead_blank}: {codes}")
            print(
                f"Summary: {files_scanned} file(s) scanned, "
                f"{files_with_file_disable} with file-disable, "
                f"{inline_dirs_total} inline directive line(s), "
                f"{next_dirs_total} disable-next directive line(s)"
            )
            return

    # Fix macro helpers and list/explain
    if ns.list_fix_macros or ns.explain_macro:
        macros = {
            '@empty-branches': ['L3033','L3034','L3035','L3036','L3037'],
            '@redundant-parens': ['L3026','L3027','L3028','L3029','L3030','L3031'],
            '@style-basics': ['L3020','L3023','L3025','L3032'],
            '@all-parens-and-branches': ['L3026','L3027','L3028','L3029','L3030','L3031','L3033','L3034','L3035','L3036','L3037'],
            '@safe-default-fixes': ['L2006','L3020','L3024','L3021','L3023','L3022','L3025','L3026','L3027','L3028','L3029','L3030','L3031','L3032','L3033','L3034','L3035','L3036','L3037'],
        }
        macro_desc = {
            '@empty-branches': 'Remove empty else/elif/except/try-else/finally blocks (safely).',
            '@redundant-parens': 'Remove redundant parentheses in trivial headers and statements.',
            '@style-basics': 'Small safe style fixes: redundant bool compare, useless literal expr, double negation, redundant pass.',
            '@all-parens-and-branches': 'Combine redundant-parens and empty-branches.',
            '@safe-default-fixes': 'The default safe fixes applied when --fix is used without --fix-rules.',
        }
        if ns.explain_macro:
            m = ns.explain_macro
            if m not in macros:
                if ns.format == 'json':
                    import json
                    print(json.dumps({"error": f"Unknown macro: {m}"}, ensure_ascii=False))
                else:
                    print(f"Unknown macro: {m}")
                return
            if ns.format == 'json':
                import json
                print(json.dumps({"macro": m, "rules": macros[m]}, ensure_ascii=False))
            else:
                print(f"{m}: {', '.join(macros[m])}")
                if m in macro_desc:
                    print(f"Description: {macro_desc[m]}")
            return
        else:
            if ns.format == 'json':
                import json
                print(json.dumps(macros, ensure_ascii=False))
            else:
                for name in sorted(macros.keys()):
                    codes = ','.join(macros[name])
                    desc = macro_desc.get(name)
                    if desc:
                        print(f"{name}: {codes}  -  {desc}")
                    else:
                        print(f"{name}: {codes}")
            return

    if ns.list_rules:
        from .linter import get_rule_reference
        rules = get_rule_reference()
        if ns.format == 'json':
            import json
            print(json.dumps(rules, ensure_ascii=False))
        else:
            for r in rules:
                suffix = " [fixable]" if r.get('auto_fix') else ""
                print(f"{r['code']}: {r['description']} (default: {r['default_level']}){suffix}")
        return

    if ns.explain:
        from .linter import get_rule_reference
        rules = {r['code']: r for r in get_rule_reference()}
        info = rules.get(ns.explain)
        if ns.format == 'json':
            import json
            if info is None:
                print(json.dumps({"error": f"Unknown rule code: {ns.explain}"}, ensure_ascii=False))
            else:
                print(json.dumps(info, ensure_ascii=False))
        else:
            if info is None:
                print(f"Unknown rule code: {ns.explain}")
            else:
                print(f"{info['code']}: {info['description']} (default: {info['default_level']})")
                if 'auto_fix' in info:
                    print(f"Auto-fix: {'yes' if info['auto_fix'] else 'no'}")
                if 'hint' in info and info['hint']:
                    print(f"Hint: {info['hint']}")
                if 'example' in info and info['example']:
                    print("Example:\n" + info['example'])
        return

    # Special stdin/stdout mode for fixing with '-' as the only path
    if (ns.fix or ns.fix_diff) and ns.paths and len(ns.paths) == 1 and ns.paths[0] == '-':
        original = sys.stdin.read()
        # Validate/expand fix rules if provided
        known_macros = {"@empty-branches", "@redundant-parens", "@style-basics", "@all-parens-and-branches", "@safe-default-fixes"}
        try:
            from .linter import RULES as _RULES
            known_rules = set(_RULES.keys())
        except Exception:
            known_rules = set()
        def _parse_fix_rules(spec: str | None) -> list[str] | None:
            if not spec:
                return None
            import re as _re
            toks = [r.strip() for r in _re.split(r"[\s,]+", spec) if r.strip()]
            seen_warned: set[str] = set()
            for r in toks:
                if r.startswith('@'):
                    if (r not in known_macros) and (r not in seen_warned):
                        print(f"Warning: unknown fix macro '{r}' (will be ignored)", file=sys.stderr)
                        seen_warned.add(r)
                else:
                    if (r not in known_rules) and (r not in seen_warned):
                        print(f"Warning: unknown fix rule '{r}' (will be ignored)", file=sys.stderr)
                        seen_warned.add(r)
            return toks
        wanted = _parse_fix_rules(ns.fix_rules) if getattr(ns, 'fix_rules', None) else None
        dnm = None
        try:
            dnm = cfg.get('lint', {}).get('disable_next_mode')
        except Exception:
            dnm = None
        fixed, changed = apply_fixes(original, rules=wanted, disable_next_mode=dnm)
        if ns.fix_diff:
            import difflib
            diff = difflib.unified_diff(
                original.splitlines(keepends=True),
                fixed.splitlines(keepends=True),
                fromfile='<stdin>',
                tofile='<stdin> (fixed)'
            )
            sys.stdout.write(''.join(diff))
        else:
            sys.stdout.write(fixed)
        return

    # Load ignore patterns
    lint_ignore: list[str] = []
    li = Path(".ellintignore")
    if li.exists():
        try:
            for line in li.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith('#'):
                    continue
                lint_ignore.append(s)
        except Exception:
            pass
    for pat in cfg.get('lint', {}).get('ignore', []) or []:
        if isinstance(pat, str):
            lint_ignore.append(pat)

    def _flag_with_value_provided(name: str) -> bool:
        return any(a == name or a.startswith(name + '=') for a in provided_args)
    if (ns.fail_on == 'error') and (not _flag_with_value_provided('--fail-on')):
        fo = cfg.get('lint', {}).get('fail_on')
        if fo in ('error', 'warning'):
            ns.fail_on = fo

    if (not ns.quiet) and ('--quiet' not in provided_args):
        q = cfg.get('lint', {}).get('quiet')
        if isinstance(q, bool):
            ns.quiet = q

    if ('--summary' not in provided_args) and ('--summary-only' not in provided_args):
        s = cfg.get('lint', {}).get('summary')
        if isinstance(s, bool):
            ns.summary = s
        so = cfg.get('lint', {}).get('summary_only')
        if isinstance(so, bool):
            ns.summary_only = so

    if not any(a == '--color' or a.startswith('--color=') for a in provided_args):
        c = cfg.get('lint', {}).get('color')
        if c in ('auto', 'always', 'never'):
            ns.color = c

    def _flag_present(name: str) -> bool:
        return any(a == name or a.startswith(name + '=') for a in provided_args)
    if (not _flag_present('--fix')) and (not _flag_present('--fix-diff')):
        fx = cfg.get('lint', {}).get('fix')
        if isinstance(fx, bool):
            ns.fix = fx
        if not ns.fix_rules:
            fr = cfg.get('lint', {}).get('fix_rules')
            if isinstance(fr, list) and all(isinstance(x, str) for x in fr):
                ns.fix_rules = ','.join(fr)
            elif isinstance(fr, str):
                ns.fix_rules = fr

    if ns.summary_only:
        ns.quiet = True

    known_macros = {"@empty-branches", "@redundant-parens", "@style-basics", "@all-parens-and-branches", "@safe-default-fixes"}
    try:
        from .linter import RULES as _RULES
        known_rules = set(_RULES.keys())
    except Exception:
        known_rules = set()

    def _parse_fix_rules(spec: str | None) -> list[str] | None:
        if not spec:
            return None
        import re as _re
        toks = [r.strip() for r in _re.split(r"[\s,]+", spec) if r.strip()]
        seen_warned: set[str] = set()
        for r in toks:
            if r.startswith('@'):
                if (r not in known_macros) and (r not in seen_warned):
                    print(f"Warning: unknown fix macro '{r}' (will be ignored)", file=sys.stderr)
                    seen_warned.add(r)
            else:
                if (r not in known_rules) and (r not in seen_warned):
                    print(f"Warning: unknown fix rule '{r}' (will be ignored)", file=sys.stderr)
                    seen_warned.add(r)
        return toks

    # Expand targets
    targets: list[Path] = []
    for pattern in ns.paths:
        p = Path(pattern)
        if p.is_dir():
            targets.extend(sorted(p.rglob("*.el")))
            continue
        matched = [Path(x) for x in _glob.glob(pattern, recursive=True)]
        if matched:
            targets.extend([m for m in matched if m.is_file()])
        else:
            targets.append(p)

    if lint_ignore:
        def _l_ignored(path: Path) -> bool:
            p = path.as_posix()
            return any(fnmatch.fnmatch(p, pat) for pat in lint_ignore)
        targets = [t for t in targets if not _l_ignored(t)]

    had_error = False
    had_warning = False
    total_errors = 0
    total_warnings = 0
    files_with_issues: set[str] = set()
    accum: list[dict[str, Any]] = []

    rule_cfg: dict[str, bool] = {}
    if isinstance(cfg.get('lint', {}).get('rules'), dict):
        for k, v in cfg.get('lint', {}).get('rules', {}).items():
            if isinstance(k, str) and isinstance(v, bool):
                rule_cfg[k] = v

    level_overrides: dict[str, str] = {}
    if isinstance(cfg.get('lint', {}).get('levels'), dict):
        for k, v in cfg.get('lint', {}).get('levels', {}).items():
            if isinstance(k, str) and v in ('error', 'warning'):
                level_overrides[k] = v

    def _supports_color() -> bool:
        try:
            return sys.stdout.isatty()
        except Exception:
            return False
    color_mode = ns.color
    use_color = False
    if color_mode == 'always':
        use_color = True
    elif color_mode == 'never':
        use_color = False
    else:
        use_color = _supports_color()

    RESET = "\x1b[0m"
    RED = "\x1b[31m"
    YELLOW = "\x1b[33m"

    jobs = 1
    if getattr(ns, 'jobs', None):
        try:
            jobs = max(1, int(ns.jobs))
        except Exception:
            jobs = 1
    else:
        try:
            jv = cfg.get('lint', {}).get('jobs')
            if isinstance(jv, (int, float)):
                jobs = max(1, int(jv))
        except Exception:
            jobs = 1
    parallel_ok = (jobs > 1) and (not ns.fix) and (not ns.fix_diff)
    if (ns.fix or ns.fix_diff) and jobs > 1:
        try:
            print("Note: --jobs is ignored when applying fixes; running sequentially.", file=sys.stderr)
        except Exception:
            pass

    # Pre-read files
    to_process: list[tuple[Path, str]] = []
    for t in targets:
        try:
            src = t.read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"File not found: {t}", file=sys.stderr)
            had_error = True
            continue
        to_process.append((t, src))

    # Pre-parse for AST and suppressions reuse
    from .lexer import Lexer as _Lexer
    from .parser import Parser as _Parser
    def _prepare(arg: tuple[Path, str]) -> tuple[Path, Any, Any]:
        pt, text = arg
        cleaned = preprocess_source(text)
        suppressions = compute_suppressions(cleaned)
        toks = _Lexer(cleaned).lex()
        prog = _Parser(toks).parse()
        return (pt, prog, suppressions)

    prepared: list[tuple[Path, Any, Any]] = []
    pre_results: dict[Path, list] = {}
    for tp in to_process:
        try:
            prepared.append(_prepare(tp))
        except Exception:
            pt, src = tp
            di = lint_source(src, str(pt), rules=rule_cfg if rule_cfg else None)
            prepared.append((pt, None, None))
            pre_results[pt] = di

    def _lint_prepared(arg: tuple[Path, Any, Any]) -> tuple[Path, list]:
        pt, prog, sup = arg
        if prog is None:
            return (pt, pre_results.get(pt, []))
        di = lint_ast(prog, str(pt), rules=rule_cfg if rule_cfg else None, suppressions=sup)
        return (pt, di)

    results: dict[Path, list] = {}
    if parallel_ok and prepared:
        with _fut.ThreadPoolExecutor(max_workers=jobs) as ex:
            futs = {ex.submit(_lint_prepared, item): item[0] for item in prepared}
            for f in _fut.as_completed(futs):
                pt, di = f.result()
                results[pt] = di

    for idx, (t, src) in enumerate(to_process):
        if not parallel_ok:
            fixed_changed = False
            if ns.fix or ns.fix_diff:
                wanted = None
                if ns.fix_rules:
                    wanted = _parse_fix_rules(ns.fix_rules)
                dnm = None
                try:
                    dnm = cfg.get('lint', {}).get('disable_next_mode')
                except Exception:
                    dnm = None
                try:
                    pt2, prog2, sup2 = prepared[idx]
                    lead_blank = 0
                    for ch in src:
                        if ch == '\n':
                            lead_blank += 1
                            continue
                        if ch == '\r':
                            continue
                        break
                    precomp = None
                    if sup2 is not None:
                        cleaned_src = preprocess_source(src)
                        precomp = (cleaned_src, sup2[0], sup2[1], sup2[2], lead_blank)
                    new_src, changed = apply_fixes(src, rules=wanted, disable_next_mode=dnm, _precomputed=precomp)
                except Exception:
                    new_src, changed = apply_fixes(src, rules=wanted, disable_next_mode=dnm)
                if changed:
                    fixed_changed = True
                    if ns.fix_diff:
                        import difflib
                        diff = difflib.unified_diff(
                            src.splitlines(keepends=True),
                            new_src.splitlines(keepends=True),
                            fromfile=str(t),
                            tofile=f"{t} (fixed)",
                        )
                        sys.stdout.write(''.join(diff))
                    else:
                        try:
                            t.write_text(new_src, encoding="utf-8")
                            src = new_src
                        except Exception:
                            pass
            try:
                if fixed_changed and not ns.fix_diff:
                    diags = lint_source(src, str(t), rules=rule_cfg if rule_cfg else None)
                else:
                    pt2, prog2, sup2 = prepared[idx]
                    if prog2 is not None:
                        diags = lint_ast(prog2, str(t), rules=rule_cfg if rule_cfg else None, suppressions=sup2)
                    else:
                        diags = pre_results.get(t, [])
            except Exception:
                diags = lint_source(src, str(t), rules=rule_cfg if rule_cfg else None)
        else:
            diags = results.get(t, [])

        if level_overrides:
            for d in diags:
                if d.code in level_overrides:
                    d.level = level_overrides[d.code]

        if ns.format == 'json':
            import json
            for d in diags:
                accum.append({
                    'filename': d.filename,
                    'line': d.line,
                    'level': d.level,
                    'code': d.code,
                    'message': d.message,
                })
            if any(d.level == 'error' for d in diags):
                had_error = True
            if any(d.level == 'warning' for d in diags):
                had_warning = True
            for d in diags:
                if d.level == 'error':
                    total_errors += 1
                elif d.level == 'warning':
                    total_warnings += 1
            if diags:
                files_with_issues.add(str(t))
        else:
            for d in diags:
                if not ns.quiet:
                    if use_color:
                        color = RED if d.level == 'error' else YELLOW
                        print(f"{d.filename}:{d.line}: {color}{d.level}{RESET} {d.code}: {d.message}")
                    else:
                        print(f"{d.filename}:{d.line}: {d.level} {d.code}: {d.message}")
                if d.level == 'error':
                    had_error = True
                    total_errors += 1
                if d.level == 'warning':
                    had_warning = True
                    total_warnings += 1
            if diags:
                files_with_issues.add(str(t))

    if ns.format == 'json':
        import json
        if ns.json_summary or ns.json_summary_only:
            by_level: dict[str, int] = {'error': 0, 'warning': 0}
            by_code: dict[str, int] = {}
            by_file: dict[str, dict[str, int]] = {}
            for d in accum:
                lvl = d.get('level', 'warning')
                by_level[lvl] = by_level.get(lvl, 0) + 1
                code = d.get('code')
                if code:
                    by_code[code] = by_code.get(code, 0) + 1
                fn = d.get('filename', '<stdin>')
                ent = by_file.get(fn) or {'error': 0, 'warning': 0, 'total': 0}
                ent[lvl] = ent.get(lvl, 0) + 1
                ent['total'] += 1
                by_file[fn] = ent
            summary = {
                'by_level': by_level,
                'by_code': by_code,
                'by_file': by_file,
                'total': len(accum),
            }
            if ns.json_summary_only:
                print(json.dumps(summary, ensure_ascii=False))
            else:
                out = {'diagnostics': accum, 'summary': summary}
                print(json.dumps(out, ensure_ascii=False))
        else:
            print(json.dumps(accum, ensure_ascii=False))
    else:
        if ns.quiet or ns.summary or ns.summary_only:
            if use_color:
                summary_line = (
                    f"Summary: {RED}{total_errors} error(s){RESET}, "
                    f"{YELLOW}{total_warnings} warning(s){RESET}, "
                    f"{len(files_with_issues)} file(s) with issues"
                )
            else:
                summary_line = (
                    f"Summary: {total_errors} error(s), {total_warnings} warning(s), {len(files_with_issues)} file(s) with issues"
                )
            print(summary_line)
    if had_error or (had_warning and ns.fail_on == 'warning'):
        sys.exit(1)
