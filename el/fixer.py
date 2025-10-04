from __future__ import annotations

import re
from typing import Tuple, Iterable, Optional, Set, Dict

# Global suppression context (populated by apply_fixes using linter's parser)
_SUPPRESS_DISABLE_ON_LINE: Dict[int, Set[str]] | None = None
_SUPPRESS_DISABLE_NEXT: Dict[int, Set[str]] | None = None
# Effective disable-next mapping that targets the next code-bearing line (skips blank/comment-only lines)
_SUPPRESS_DISABLE_NEXT_EFFECTIVE: Dict[int, Set[str]] | None = None
_SUPPRESS_LINE_OFFSET: int = 0  # number of leading blank lines removed by preprocess_source


def _set_current_suppressions(
    disable_on_line: Dict[int, Set[str]] | None,
    disable_next: Dict[int, Set[str]] | None,
    *,
    line_offset: int = 0,
    disable_next_effective: Dict[int, Set[str]] | None = None,
) -> None:
    """Set the current suppression maps for fixers to consult per-line.
    Keys are 1-based line numbers in the normalized source string.
    """
    global _SUPPRESS_DISABLE_ON_LINE, _SUPPRESS_DISABLE_NEXT, _SUPPRESS_DISABLE_NEXT_EFFECTIVE, _SUPPRESS_LINE_OFFSET
    _SUPPRESS_DISABLE_ON_LINE = disable_on_line or {}
    _SUPPRESS_DISABLE_NEXT = disable_next or {}
    _SUPPRESS_DISABLE_NEXT_EFFECTIVE = disable_next_effective or {}
    _SUPPRESS_LINE_OFFSET = max(0, int(line_offset))


def _is_disabled_for_line(code: str, line_no_1based: int) -> bool:
    """Return True if the given rule code is suppressed for the provided line via
    inline 'ellint: disable=' on that line or 'ellint: disable-next=' on the previous line.
    File-level suppression is handled separately in apply_fixes.
    """
    on = _SUPPRESS_DISABLE_ON_LINE or {}
    dn = _SUPPRESS_DISABLE_NEXT or {}
    dne = _SUPPRESS_DISABLE_NEXT_EFFECTIVE or {}
    # Map original line to preprocessed line by subtracting leading blank offset
    pp_line = line_no_1based - (_SUPPRESS_LINE_OFFSET or 0)
    codes = on.get(pp_line)
    if codes and ('all' in codes or code in codes):
        return True
    prev_codes = dn.get(pp_line - 1)
    if prev_codes and ('all' in prev_codes or code in prev_codes):
        return True
    eff_codes = dne.get(pp_line)
    if eff_codes and ('all' in eff_codes or code in eff_codes):
        return True
    return False


def _fix_redundant_bool(src: str) -> Tuple[str, bool]:
    """Fix L3020 redundant boolean comparisons conservatively.
    Patterns handled (lowercase booleans):
      expr == true   -> expr
      expr != true   -> not expr
      expr == false  -> not expr
      expr != false  -> expr
    Only for simple identifiers/attribute chains or parenthesized expressions on the left.
    """
    changed = False

    def _repl(pattern: str, repl):
        nonlocal src, changed
        new_src, n = re.subn(pattern, repl, src)
        if n:
            changed = True
            src = new_src

    ident = r"(?:[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)"
    group = rf"(?:{ident}|\([^\n\r()]+\))"

    # Order matters to avoid interfering patterns
    _repl(rf"\b({group})\s*==\s*true\b", r"\1")
    _repl(rf"\b({group})\s*!=\s*true\b", r"not \1")
    _repl(rf"\b({group})\s*==\s*false\b", r"not \1")
    _repl(rf"\b({group})\s*!=\s*false\b", r"\1")
    return src, changed


def _fix_double_negation(src: str) -> Tuple[str, bool]:
    """Fix L3025: simplify double negations 'not not x' -> 'x' for simple x.
    Conservative: only for identifiers/attribute chains or parenthesized simple identifiers.
    Avoids interfering with 'not in' (membership) by matching the exact 'not not' sequence.
    """
    changed = False
    ident = r"(?:[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)"
    group = rf"(?:{ident}|\({ident}\))"

    def _repl(m):
        nonlocal changed
        changed = True
        return m.group(1)

    import re as _re
    new_src, n = _re.subn(rf"\bnot\s+not\s+({group})(?!\s*[\(\[])", _repl, src)
    if n:
        src = new_src
    return src, changed


def _dedent_line(line: str, nspaces: int) -> str:
    i = 0
    while i < len(line) and i < nspaces and line[i] == ' ':
        i += 1
    return line[i:]


def _fix_unnecessary_else(src: str) -> Tuple[str, bool]:
    """Fix L3021: unwrap else after a single-statement terminator in then-branch.
    Conservative text-based approach handling the pattern:
      if <cond>:\n
          return ...|raise ...\n
      else:\n
          <block>\n
    Be careful with indentation; assumes spaces, not tabs (formatter normalizes tabs anyway).
    """
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        line = lines[i]
        # If this header line is suppressed for L3021 (inline or disable-next), keep as-is
        if _is_disabled_for_line('L3021', i + 1):
            out.append(line)
            i += 1
            continue
        # Match an if line with trailing colon
        m_if = re.match(r"^(\s*)if\b.*:\s*(?:#.*)?\r?\n$", line)
        if not m_if:
            out.append(line)
            i += 1
            continue
        base_indent = m_if.group(1)
        # Need next non-empty line for then-body first statement
        if i + 1 >= len(lines):
            out.append(line)
            i += 1
            continue
        first_then = lines[i + 1]
        # Then-body must be indented more than base
        if not first_then.startswith(base_indent + "    "):
            out.append(line)
            i += 1
            continue
        # Then-body must be a single-line return/raise and followed immediately by an else aligned with base
        if not re.match(rf"^{re.escape(base_indent)}    (return|raise)\b.*\r?\n$", first_then):
            out.append(line)
            i += 1
            continue
        # Look ahead for an else aligned with base
        if i + 2 >= len(lines) or not re.match(rf"^{re.escape(base_indent)}else:\s*(?:#.*)?\r?\n$", lines[i + 2]):
            out.append(line)
            i += 1
            continue
        # We have the pattern. Emit the if and its single terminator, then unwrap else block by dedenting one level.
        out.append(line)
        out.append(first_then)
        # Skip 'else:'
        i_else = i + 2
        # Collect else block lines until we dedent back to base or reach EOF
        i_block = i_else + 1
        changed = True
        # Dedent each line in else block by 4 spaces when it is at least that indented
        while i_block < len(lines):
            ln = lines[i_block]
            if ln.strip() == "":
                # Preserve blank lines (but still dedent if they carry spaces)
                out.append(_dedent_line(ln, 4))
                i_block += 1
                continue
            # If this line has indentation less than or equal to base, the else-block ended
            if not ln.startswith(base_indent + "    "):
                break
            # Dedent a single level from else-block lines
            out.append(_dedent_line(ln, 4))
            i_block += 1
        # Advance i to after the else-block
        i = i_block
        continue
    return ("".join(out), changed)


def _fix_useless_exprstmt(src: str) -> Tuple[str, bool]:
    """Fix L3023: remove single-line literal-only expression statements.
    Conservative: only deletes lines consisting solely of a simple literal expression:
      - numeric literal (int/float)
      - boolean/null literal (true/false/null)
      - double-quoted string literal, optionally interpolated (starts with $) with no newlines
      - single-line collection literals: [], {}, (), {a: b} but only when they fit on one line
    It does NOT attempt multi-line literals or complex nesting.
    Trailing comments are not preserved for removed lines.
    """
    lines = src.splitlines(True)
    out: list[str] = []
    changed = False
    lit_num = r"\d+(?:_\d+)*(?:\.\d+(?:_\d+)*)?"  # simple int/float with optional underscores
    lit_bool_null = r"(?:true|false|null)"
    lit_str = r"(?:\$?\"[^\n\r\"]*\")"  # simple double-quoted or interpolated string without escapes/newlines
    lit_coll = r"(?:\[[^\n\r\]]*\]|\{[^\n\r\}]*\}|\([^\n\r\)]*\))"
    # Only whitespace + literal + optional whitespace
    pat = re.compile(rf"^\s*(?:{lit_num}|{lit_bool_null}|{lit_str}|{lit_coll})\s*(?:#.*)?\r?$")
    for ln in lines:
        if pat.match(ln):
            changed = True
            continue
        out.append(ln)
    return ("".join(out), changed)


def _fix_return_bool_if(src: str) -> Tuple[str, bool]:
    """Fix L3024: simplify
        if cond:\n    return true\nelse:\n    return false
    -> return cond
    and the negated variant (true/false swapped).
    Conservative: requires strictly the 4-line shape with exact single-line returns and consistent indentation.
    """
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        line = lines[i]
        if _is_disabled_for_line('L3024', i + 1):
            out.append(line)
            i += 1
            continue
        m_if = re.match(r"^(\s*)if\s+(.*?)\s*:\s*(?:#.*)?\r?\n$", line)
        if not m_if or ('ellint: disable' in line):
            out.append(line)
            i += 1
            continue
        base_indent = m_if.group(1)
        cond = m_if.group(2)
        # Need the next two lines: indented return <bool> and aligned else:
        if i + 2 >= len(lines):
            out.append(line)
            i += 1
            continue
        then_ln = lines[i + 1]
        else_ln = lines[i + 2]
        if not then_ln.startswith(base_indent + "    "):
            out.append(line)
            i += 1
            continue
        m_then = re.match(rf"^{re.escape(base_indent)}    return\s+(true|false)\s*(?:#.*)?\r?\n$", then_ln)
        if not m_then or ('ellint: disable' in then_ln):
            out.append(line)
            i += 1
            continue
        if not re.match(rf"^{re.escape(base_indent)}else:\s*(?:#.*)?\r?\n$", else_ln) or ('ellint: disable' in else_ln):
            out.append(line)
            i += 1
            continue
        # Need the else-body first line
        if i + 3 >= len(lines):
            out.append(line)
            i += 1
            continue
        else_body_ln = lines[i + 3]
        m_else_ret = re.match(rf"^{re.escape(base_indent)}    return\s+(true|false)\s*(?:#.*)?\r?\n$", else_body_ln)
        if not m_else_ret or ('ellint: disable' in else_body_ln):
            out.append(line)
            i += 1
            continue
        # Ensure the else-block doesn't have additional statements immediately following at same indent level
        # We only transform the minimal 4-line block, or if subsequent lines are dedented to base or less.
        # For safety, require that either EOF or next line after else return is not further indented under else.
        j = i + 4
        if j < len(lines):
            nxt = lines[j]
            if nxt.startswith(base_indent + "    "):
                # More statements in else-block; skip transformation for safety
                out.append(line)
                i += 1
                continue
        then_bool = m_then.group(1)
        else_bool = m_else_ret.group(1)
        if then_bool == 'true' and else_bool == 'false':
            out.append(f"{base_indent}return {cond}\n")
            changed = True
            # Skip the 4-line block
            i += 4
            continue
        if then_bool == 'false' and else_bool == 'true':
            out.append(f"{base_indent}return not {cond}\n")
            changed = True
            i += 4
            continue
        # Otherwise, keep as-is
        out.append(line)
        i += 1
    return ("".join(out), changed)


def _fix_redundant_parens_if(src: str) -> Tuple[str, bool]:
    """Fix L3026: remove redundant parentheses around ultra-simple if conditions.
    Transforms: if (x): -> if x: and if (obj.attr): -> if obj.attr:
    Conservative: only identifiers or attribute chains; avoids touching anything with operators, calls, or subscripts.
    """
    changed = False
    ident = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    import re as _re
    def _repl(m):
        nonlocal changed
        # compute 1-based line where the match begins
        line_no = src[: m.start()].count('\n') + 1
        # Extra safety: if this exact line has an inline disable for L3026 (or all), skip
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3026' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3026', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        kw = m.group(2)
        inner = m.group(3)
        return f"{indent}{kw} {inner}:"
    pattern = _re.compile(rf"^(\s*)(if|elif)\s*\(\s*({ident})\s*\)\s*:\s*(?:#.*)?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_redundant_parens_while(src: str) -> Tuple[str, bool]:
    """Fix L3027: remove redundant parentheses around ultra-simple while conditions.
    Transforms: while (x): -> while x: and while (obj.attr): -> while obj.attr:
    Conservative: only identifiers or attribute chains; avoids touching anything with operators, calls, or subscripts.
    """
    changed = False
    ident = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    import re as _re
    def _repl(m):
        nonlocal changed
        line_no = src[: m.start()].count('\n') + 1
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3027' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3027', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        inner = m.group(2)
        return f"{indent}while {inner}:"
    pattern = _re.compile(rf"^(\s*)while\s*\(\s*({ident})\s*\)\s*:\s*(?:#.*)?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_redundant_parens_return(src: str) -> Tuple[str, bool]:
    """Fix L3028: remove redundant parentheses in trivial return expressions.
    Transforms: return (x) -> return x and return (obj.attr) -> return obj.attr
    Conservative: only identifiers or attribute chains; preserves trailing comments.
    """
    changed = False
    ident = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    import re as _re
    def _repl(m):
        nonlocal changed
        line_no = src[: m.start()].count('\n') + 1
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3028' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3028', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        inner = m.group(2)
        comment = m.group(3) or ""
        return f"{indent}return {inner}{comment}"
    pattern = _re.compile(rf"^(\s*)return\s*\(\s*({ident})\s*\)\s*(#.*)?\r?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_redundant_parens_assign(src: str) -> Tuple[str, bool]:
    """Fix L3029: remove redundant parentheses in trivial assignments.
    Transforms: name = (x) -> name = x and name = (obj.attr) -> name = obj.attr
    Conservative: only simple left-hand name and identifiers/attribute chains on the right; preserves trailing comments.
    """
    changed = False
    name = r"[A-Za-z_][A-Za-z0-9_]*"
    simple = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    import re as _re
    def _repl(m):
        nonlocal changed
        line_no = src[: m.start()].count('\n') + 1
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3029' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3029', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        lhs = m.group(2)
        inner = m.group(3)
        comment = m.group(4) or ""
        return f"{indent}{lhs} = {inner}{comment}"
    pattern = _re.compile(rf"^(\s*)({name})\s*=\s*\(\s*({simple})\s*\)\s*(#.*)?\r?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_redundant_parens_for(src: str) -> Tuple[str, bool]:
    """Fix L3030: remove redundant parentheses around trivial for-in iterables.
    Transforms: for x in (y): -> for x in y and for k in (obj.attr): -> for k in obj.attr
    Conservative: only identifiers or attribute chains; preserves trailing comments.
    """
    changed = False
    ident = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    import re as _re

    def _repl(m):
        nonlocal changed
        line_no = src[: m.start()].count('\n') + 1
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3030' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3030', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        target = m.group(2).strip()
        inner = m.group(3)
        comment = m.group(4) or ""
        return f"{indent}for {target} in {inner}:{comment}"

    pattern = _re.compile(rf"^(\s*)for\s+(.+?)\s+in\s*\(\s*({ident})\s*\)\s*:\s*(#.*)?\r?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_redundant_parens_with(src: str) -> Tuple[str, bool]:
    """Fix L3031: remove redundant parentheses around trivial with expressions.
    Transforms: with (x): -> with x: and with (obj.attr) as y: -> with obj.attr as y:
    Conservative: only identifiers or attribute chains; preserves trailing comments and optional 'as name'.
    """
    changed = False
    ident = r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*"
    name = r"[A-Za-z_][A-Za-z0-9_]*"
    import re as _re

    def _repl(m):
        nonlocal changed
        line_no = src[: m.start()].count('\n') + 1
        txt = m.group(0)
        h = txt.find('#')
        if h != -1:
            ctext = txt[h+1:].strip()
            if ctext.startswith('ellint:'):
                rest = ctext[len('ellint:'):].strip()
                if rest.startswith('disable='):
                    val = rest[len('disable='):].strip()
                    codes = {c.strip() for c in val.split(',') if c.strip()}
                    if ('all' in codes) or ('L3031' in codes):
                        return m.group(0)
        if _is_disabled_for_line('L3031', line_no):
            return m.group(0)
        changed = True
        indent = m.group(1)
        inner = m.group(2)
        asname = m.group(3)
        comment = m.group(4) or ""
        tail = f" as {asname}" if asname else ""
        return f"{indent}with {inner}{tail}:{comment}"

    pattern = _re.compile(rf"^(\s*)with\s*\(\s*({ident})\s*\)\s*(?:as\s+({name}))?\s*:\s*(#.*)?\r?$", _re.M)
    src2, n = pattern.subn(_repl, src)
    if n:
        src = src2
    return src, changed


def _fix_unused_imports(src: str) -> Tuple[str, bool]:
    """Fix L2006: remove unused simple module-scope imports.
    Very conservative: only removes single-name import lines like:
      import pkg
      import pkg.sub
      import pkg as alias
    It does NOT modify comma-separated imports or 'from X import Y' forms.
    It skips lines with an inline 'ellint: disable' directive.
    Bound name considered:
      - alias when present
      - otherwise top-level package name for dotted imports
    Usage detection is a simple word-boundary search in the rest of the file.
    """
    lines = src.splitlines(True)
    out: list[str] = []
    changed = False
    # Pattern capturing a simple import line
    pat = re.compile(r"^(\s*)import\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?\s*(?:#.*)?\r?$")
    from_pat = re.compile(r"^(\s*)from\s+[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*\s+import\s+.*$")
    from_single_pat = re.compile(r"^(\s*)from\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s+import\s+([A-Za-z_][A-Za-z0-9_]*)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?\s*(?:#.*)?\r?$")
    # Multi-name from-import (comma-separated). Conservative: only handle simple names with optional 'as alias'.
    from_multi_pat = re.compile(r"^(\s*)from\s+([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s+import\s+(.+?)\s*(?:#.*)?\r?$")
    text = "".join(lines)
    for idx, ln in enumerate(lines):
        # Try matching 'import ...' first
        m = pat.match(ln)
        if not m:
            # Try matching 'from X import name' single-name form
            fm = from_single_pat.match(ln)
            if fm and 'ellint: disable' not in ln:
                alias = fm.group(4)
                orig = fm.group(3)
                bound = alias if alias else orig
                raw_rest = ("".join(lines[:idx]) + "".join(lines[idx+1:]))
                # Exclude any import lines from usage detection
                rest_lines = raw_rest.splitlines()
                filtered = []
                for rln in rest_lines:
                    if pat.match(rln) or from_pat.match(rln):
                        continue
                    filtered.append(rln)
                rest = "\n".join(filtered)
                if re.search(rf"\b{re.escape(bound)}\b", rest):
                    out.append(ln)
                else:
                    changed = True
                continue
            # Try matching a simple multi-name from-import; remove only if ALL names unused
            fmm = from_multi_pat.match(ln)
            if fmm and 'ellint: disable' not in ln:
                names_part = fmm.group(3)
                # Split by commas and validate each name piece
                parts = [p.strip() for p in names_part.split(',') if p.strip()]
                bound_names: list[str] = []
                simple_piece = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)(?:\s+as\s+([A-Za-z_][A-Za-z0-9_]*))?$")
                all_simple = True
                for piece in parts:
                    sm = simple_piece.match(piece)
                    if not sm:
                        all_simple = False
                        break
                    orig = sm.group(1)
                    alias = sm.group(2)
                    bound_names.append(alias if alias else orig)
                # If not all pieces are simple (e.g., '*', parentheses, or attr), bail out and keep line
                if not all_simple or not bound_names or len(bound_names) < 2:
                    out.append(ln)
                    continue
                raw_rest = ("".join(lines[:idx]) + "".join(lines[idx+1:]))
                # Exclude import lines from usage detection
                rest_lines = raw_rest.splitlines()
                filtered = []
                for rln in rest_lines:
                    if pat.match(rln) or from_pat.match(rln):
                        continue
                    filtered.append(rln)
                rest = "\n".join(filtered)
                any_used = any(re.search(rf"\b{re.escape(b)}\b", rest) for b in bound_names)
                if any_used:
                    out.append(ln)
                else:
                    changed = True
                continue
            # Not a simple import nor a single-name from-import: keep
            out.append(ln)
            continue
        if 'ellint: disable' in ln:
            out.append(ln)
            continue
        full = m.group(2)
        alias = m.group(3)
        bound = alias if alias else full.split('.', 1)[0]
        # Build the rest of the file excluding this line
        raw_rest = ("".join(lines[:idx]) + "".join(lines[idx+1:]))
        # Exclude import lines from usage detection
        rest_lines = raw_rest.splitlines()
        filtered = []
        for rln in rest_lines:
            if pat.match(rln) or from_pat.match(rln):
                continue
            filtered.append(rln)
        rest = "\n".join(filtered)
        # Word-boundary search for bound name usage in non-import lines
        if re.search(rf"\b{re.escape(bound)}\b", rest):
            out.append(ln)
            continue
        # Remove the line
        changed = True
        # Skip appending
    return ("".join(out), changed)


def _fix_dead_store_adjacent(src: str) -> Tuple[str, bool]:
    """Fix L3022: remove an immediately-overwritten simple assignment.
    Pattern (with optional blank/comment lines in between):
      <indent>name = <simple_rhs>
      [blank/comment lines]*
      <indent>name = <anything>
    Only the first assignment is removed. Simple RHS limits to literals or identifiers to reduce risk.
    """
    lines = src.splitlines(True)
    changed = False
    # regex for simple rhs: number|bool|null|"string"|identifier (no calls or subscripts)
    lit_num = r"\d+(?:_\d+)*(?:\.\d+(?:_\d+)*)?"
    lit_bool_null = r"(?:true|false|null)"
    lit_str = r"\"[^\n\r\"]*\""
    ident = r"[A-Za-z_][A-Za-z0-9_]*"
    simple_rhs = rf"(?:{lit_num}|{lit_bool_null}|{lit_str}|{ident})"
    assign_pat = re.compile(rf"^(\s*)({ident})\s*=\s*({simple_rhs})\s*(?:#.*)?\r?$")
    generic_assign_pat = re.compile(rf"^(\s*)({ident})\s*=\s*.+\r?$")
    i = 0
    out: list[str] = []
    n = len(lines)
    while i < n:
        ln = lines[i]
        m = assign_pat.match(ln)
        if not m or ('ellint: disable' in ln):
            out.append(ln)
            i += 1
            continue
        indent, name = m.group(1), m.group(2)
        # Lookahead for next non-blank, non-comment line
        j = i + 1
        while j < n:
            nxt = lines[j]
            if nxt.strip() == "" or nxt.lstrip().startswith('#'):
                j += 1
                continue
            break
        if j < n:
            m2 = generic_assign_pat.match(lines[j])
            if m2 and m2.group(1) == indent and m2.group(2) == name and ('ellint: disable' not in lines[j]):
                # Drop the first assignment
                changed = True
                i = j  # resume from the second assignment (keep it)
                continue
        # No immediate overwrite; keep line
        out.append(ln)
        i += 1
    return ("".join(out), changed)


def _fix_redundant_pass(src: str) -> Tuple[str, bool]:
    """Fix L3032: remove 'pass' lines that are redundant within a block.
    Conservative rule: only delete a 'pass' line when the block at the same indentation
    contains at least one other non-pass code line. Never remove the sole statement of a block.
    Comments and blank lines are ignored for this purpose.
    """
    lines = src.splitlines(True)
    changed = False
    out: list[str] = []
    n = len(lines)
    import re as _re
    pass_pat = _re.compile(r"^(\s*)pass\s*(#.*)?\r?$")

    def _indent_width(s: str) -> int:
        i = 0
        while i < len(s) and s[i] == ' ':
            i += 1
        return i

    def _is_code_line_at_indent(ln: str, indent: int) -> bool:
        # True when ln is a non-blank, non-comment line whose indentation equals indent
        if ln.strip() == "":
            return False
        # Count leading spaces
        w = _indent_width(ln)
        if w != indent:
            return False
        # Check if first non-space is comment
        stripped = ln[w:]
        if stripped.lstrip().startswith('#'):
            return False
        # It's code; whether it's a header or normal stmt doesn't matter
        # We will later ensure it's not a 'pass' line specifically
        return True

    i = 0
    while i < n:
        ln = lines[i]
        m = pass_pat.match(ln)
        if not m or ('ellint: disable' in ln) or _is_disabled_for_line('L3032', i + 1):
            out.append(ln)
            i += 1
            continue
        indent = _indent_width(m.group(1))
        # Look backwards for any same-indent non-pass code line without crossing out of block
        has_other = False
        j = i - 1
        while j >= 0:
            prev = lines[j]
            if prev.strip() == "":
                j -= 1
                continue
            w = _indent_width(prev)
            if w < indent:
                break  # left the block
            if w == indent:
                # same block level
                if pass_pat.match(prev) is None and _is_code_line_at_indent(prev, indent):
                    has_other = True
                    break
            j -= 1
        # If not found before, look forwards within the same block
        if not has_other:
            k = i + 1
            while k < n:
                nxt = lines[k]
                if nxt.strip() == "":
                    k += 1
                    continue
                w = _indent_width(nxt)
                if w < indent:
                    break
                if w == indent:
                    if pass_pat.match(nxt) is None and _is_code_line_at_indent(nxt, indent):
                        has_other = True
                        break
                k += 1
        if has_other:
            # Drop this pass line
            changed = True
            i += 1
            continue
        # Keep the pass line
        out.append(ln)
        i += 1
    return ("".join(out), changed)


def _fix_empty_else_block(src: str) -> Tuple[str, bool]:
    """Fix L3033: remove else blocks that contain only 'pass' statements (possibly multiple).
    Conservative: require that the else starts with 'else:' at some indent and the subsequent
    indented lines at that level are all 'pass' (or blanks/comments) until dedent/end.
    """
    import re as _re
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    # else pattern at a given indent
    while i < len(lines):
        ln = lines[i]
        m = _re.match(r"^(\s*)else:\s*(?:#.*)?\r?$", ln)
        if not m or ('ellint: disable' in ln) or _is_disabled_for_line('L3033', i + 1):
            out.append(ln)
            i += 1
            continue
        base_indent = m.group(1)
        # Collect else block
        j = i + 1
        only_pass = True
        while j < len(lines):
            cur = lines[j]
            if cur.strip() == "":
                j += 1
                continue
            # If dedented to base or less, block ends
            if not cur.startswith(base_indent + "    "):
                break
            # At block level: if it's a code line at same block indent and not pass, mark false
            mpass = _re.match(rf"^{_re.escape(base_indent)}    pass\s*(?:#.*)?\r?$", cur)
            mcomment = cur.lstrip().startswith('#')
            if not (mpass or mcomment or cur.strip() == ""):
                only_pass = False
            j += 1
        if only_pass:
            # Drop else: line and its block lines that are pass/comments/blank
            changed = True
            i = j
            continue
        # Not only pass: keep else as-is
        out.append(ln)
        i += 1
    return ("".join(out), changed)


def _fix_empty_finally_block(src: str) -> Tuple[str, bool]:
    """Fix L3035: remove finally blocks that contain only 'pass' (with comments/blank lines).
    Conservative: detect lines starting with 'finally:' at some indent and ensure its block
    has no real statements.
    """
    import re as _re
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        ln = lines[i]
        m = _re.match(r"^(\s*)finally:\s*(?:#.*)?$", ln)
        if not m or ('ellint: disable' in ln) or _is_disabled_for_line('L3035', i + 1):
            out.append(ln)
            i += 1
            continue
        base_indent = m.group(1)
        j = i + 1
        only_pass = True
        while j < len(lines):
            cur = lines[j]
            if cur.strip() == "":
                j += 1
                continue
            if not cur.startswith(base_indent + "    "):
                break
            mpass = _re.match(rf"^{_re.escape(base_indent)}    pass\s*(?:#.*)?\r?$", cur)
            mcomment = cur.lstrip().startswith('#')
            if not (mpass or mcomment or cur.strip() == ""):
                only_pass = False
            j += 1
        if only_pass:
            # Safety: only remove 'finally' if the corresponding 'try' has at least
            # one 'except' handler at the same indentation between try and this finally.
            # Scan backwards to find the nearest aligned 'try:' and track any 'except:' seen.
            k = i - 1
            found_try = False
            found_except = False
            while k >= 0:
                prev = lines[k]
                # Ignore blank and pure comment lines
                if prev.strip() == "" or prev.lstrip().startswith('#'):
                    k -= 1
                    continue
                # If more-indented than the clause indent, we're inside a block; skip upwards
                if prev.startswith(base_indent + "    "):
                    k -= 1
                    continue
                # If dedented less than base, keep scanning upwards (outer scope)
                if not prev.startswith(base_indent):
                    k -= 1
                    continue
                # Now at exactly the clause indentation
                if _re.match(rf"^{_re.escape(base_indent)}try:\s*(?:#.*)?\r?$", prev):
                    found_try = True
                    break
                if _re.match(rf"^{_re.escape(base_indent)}except\b.*:\s*(?:#.*)?\r?$", prev):
                    found_except = True
                    k -= 1
                    continue
                # 'else:' or other headers/code at this indent: continue scanning
                k -= 1
            if found_try and found_except:
                changed = True
                i = j
                continue
            # Otherwise, keep the finally as-is for safety
        out.append(ln)
        i += 1
    return ("".join(out), changed)


def _fix_empty_except_block(src: str) -> Tuple[str, bool]:
    """Fix L3034: remove except blocks that contain only 'pass' (with comments/blank lines),
    but only when safe: at least one other handler remains or a finally exists after try.
    Very conservative, text-based.
    """
    import re as _re
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        ln = lines[i]
        # Look for a try header; we'll scan its suite for except blocks
        mtry = _re.match(r"^(\s*)try:\s*(?:#.*)?\r?$", ln)
        if not mtry or ('ellint: disable' in ln):
            out.append(ln)
            i += 1
            continue
        base = mtry.group(1)
        out.append(ln)
        i += 1
        # Copy the try block through to the first dedent to base or until 'except'/'else'/'finally'
        # But we need to process handlers; so collect clauses and rebuild.
        start_of_clause = i
        # First, skip the indented try-block
        while i < len(lines):
            if lines[i].strip() == "":
                out.append(lines[i]); i += 1; continue
            if lines[i].startswith(base + "    "):
                out.append(lines[i]); i += 1; continue
            break
        # Now at zero or base indentation: process except/else/finally groups until dedent out of the try suite
        handlers: list[tuple[int, int, bool, bool]] = []  # (start_index, end_index_exclusive, is_empty, forced_keep)
        pending_else_start = -1
        pending_finally_start = -1
        while i < len(lines):
            cur = lines[i]
            if cur.strip() == "":
                out.append(cur); i += 1; continue
            # If dedented less than base, we've left the try/except suite
            if not cur.startswith(base):
                break
            # only consider aligned except/else/finally at base indent
            mex = _re.match(rf"^{_re.escape(base)}except\b.*:\s*(?:#.*)?\r?$", cur)
            melse = _re.match(rf"^{_re.escape(base)}else:\s*(?:#.*)?\r?$", cur)
            mfin = _re.match(rf"^{_re.escape(base)}finally:\s*(?:#.*)?\r?$", cur)
            if mex and 'ellint: disable' not in cur:
                # Scan handler block
                h_start = i
                suppressed = _is_disabled_for_line('L3034', i + 1)
                i += 1
                j = i
                only_pass = True
                while j < len(lines):
                    l2 = lines[j]
                    if l2.strip() == "":
                        j += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    mpass = _re.match(rf"^{_re.escape(base)}    pass\s*(?:#.*)?\r?$", l2)
                    mcomment = l2.lstrip().startswith('#')
                    if not (mpass or mcomment or l2.strip() == ""):
                        only_pass = False
                    j += 1
                # If suppressed via disable-next, force keep regardless of emptiness
                handlers.append((h_start, j, only_pass, bool(suppressed)))
                # Don't emit now; decide after scanning all handlers
                i = j
                continue
            elif melse or mfin:
                # Copy else/finally headers and their blocks verbatim for now
                blk_start = i
                out.append(cur)
                i += 1
                while i < len(lines):
                    l2 = lines[i]
                    if l2.strip() == "":
                        out.append(l2); i += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    out.append(l2); i += 1
                if mfin:
                    pending_finally_start = blk_start
                continue
            else:
                # Some other aligned line: we've ended the try/except chain
                break
        # Decide which handlers to keep: keep non-empty; if all empty and no finally seen in suite, keep all (unsafe to drop all)
        any_nonempty = any((not e) for (_, _, e, _) in handlers)
        saw_finally = (pending_finally_start != -1)
        for (h_start, h_end, is_empty, forced_keep) in handlers:
            if forced_keep:
                out.extend(lines[h_start:h_end])
                continue
            if is_empty and (any_nonempty or saw_finally):
                changed = True
                # Drop this handler by skipping emission entirely
                continue
            # Otherwise, emit handler lines as-is
            out.extend(lines[h_start:h_end])
        # Continue: i is already at the next clause or out of suite
        continue
    return ("".join(out), changed)


def _fix_empty_try_else_block(src: str) -> Tuple[str, bool]:
    """Fix L3036: remove 'else' blocks under try when they contain only pass/comments/blank.
    Conservative: detect 'else:' at the try/except suite indentation.
    """
    import re as _re
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        ln = lines[i]
        mtry = _re.match(r"^(\s*)try:\s*(?:#.*)?\r?$", ln)
        if not mtry or ('ellint: disable' in ln):
            out.append(ln)
            i += 1
            continue
        base = mtry.group(1)
        out.append(ln)
        i += 1
        # Copy try block lines
        while i < len(lines):
            if lines[i].strip() == "":
                out.append(lines[i]); i += 1; continue
            if lines[i].startswith(base + "    "):
                out.append(lines[i]); i += 1; continue
            break
        # Now process subsequent clauses until dedent
        while i < len(lines):
            cur = lines[i]
            if cur.strip() == "":
                out.append(cur); i += 1; continue
            if not cur.startswith(base):
                break
            melse = _re.match(rf"^{_re.escape(base)}else:\s*(?:#.*)?\r?$", cur)
            mex = _re.match(rf"^{_re.escape(base)}except\b.*:\s*(?:#.*)?\r?$", cur)
            mfin = _re.match(rf"^{_re.escape(base)}finally:\s*(?:#.*)?\r?$", cur)
            if melse and 'ellint: disable' not in cur and not _is_disabled_for_line('L3036', i + 1):
                # Check if else block only has pass/comments/blank
                j = i + 1
                only_pass = True
                while j < len(lines):
                    l2 = lines[j]
                    if l2.strip() == "":
                        j += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    mpass = _re.match(rf"^{_re.escape(base)}    pass\s*(?:#.*)?\r?$", l2)
                    mcomment = l2.lstrip().startswith('#')
                    if not (mpass or mcomment or l2.strip() == ""):
                        only_pass = False
                    j += 1
                if only_pass:
                    changed = True
                    i = j
                    continue
                # else has real code; keep it
                out.append(cur); i += 1
                continue
            elif mex or mfin:
                out.append(cur); i += 1
                # copy their block
                while i < len(lines):
                    l2 = lines[i]
                    if l2.strip() == "":
                        out.append(l2); i += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    out.append(l2); i += 1
                continue
            else:
                break
        continue
    return ("".join(out), changed)


def _fix_empty_elif_block(src: str) -> Tuple[str, bool]:
    """Fix L3037: remove elif blocks that contain only 'pass' (with comments/blank lines).
    Conservative, text-based; operates within an if/elif[/elif...] chain.
    """
    import re as _re
    lines = src.splitlines(True)
    out: list[str] = []
    i = 0
    changed = False
    while i < len(lines):
        ln = lines[i]
        mif = _re.match(r"^(\s*)if\b.*:\s*(?:#.*)?\r?$", ln)
        if not mif or ('ellint: disable' in ln):
            out.append(ln)
            i += 1
            continue
        base = mif.group(1)
        # Emit the if header
        out.append(ln)
        i += 1
        # Copy the if block
        while i < len(lines):
            if lines[i].strip() == "":
                out.append(lines[i]); i += 1; continue
            if lines[i].startswith(base + "    "):
                out.append(lines[i]); i += 1; continue
            break
        # Process a run of elif/else clauses
        while i < len(lines):
            cur = lines[i]
            if cur.strip() == "":
                out.append(cur); i += 1; continue
            if not cur.startswith(base):
                break
            melif = _re.match(rf"^{_re.escape(base)}elif\b.*:\s*(?:#.*)?\r?$", cur)
            melse = _re.match(rf"^{_re.escape(base)}else:\s*(?:#.*)?\r?$", cur)
            if melif and 'ellint: disable' not in cur and not _is_disabled_for_line('L3037', i + 1):
                # Check body
                j = i + 1
                only_pass = True
                while j < len(lines):
                    l2 = lines[j]
                    if l2.strip() == "":
                        j += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    mpass = _re.match(rf"^{_re.escape(base)}    pass\s*(?:#.*)?\r?$", l2)
                    mcomment = l2.lstrip().startswith('#')
                    if not (mpass or mcomment or l2.strip() == ""):
                        only_pass = False
                    j += 1
                if only_pass:
                    changed = True
                    i = j
                    continue
                # keep elif and its block
                out.append(cur); i += 1
                while i < len(lines):
                    l2 = lines[i]
                    if l2.strip() == "":
                        out.append(l2); i += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    out.append(l2); i += 1
                continue
            elif melse:
                out.append(cur); i += 1
                # copy else block
                while i < len(lines):
                    l2 = lines[i]
                    if l2.strip() == "":
                        out.append(l2); i += 1; continue
                    if not l2.startswith(base + "    "):
                        break
                    out.append(l2); i += 1
                continue
            else:
                break
        continue
    return ("".join(out), changed)

def apply_fixes(src: str, rules: Optional[Iterable[str]] = None, *, disable_next_mode: Optional[str] = None, _precomputed: Optional[tuple] = None) -> Tuple[str, bool]:
    """Apply available conservative fixes and return (new_src, changed).
    rules: optional iterable of rule codes to apply (e.g., {"L3020","L3021"}).
           When None, all known safe fixes are applied.
    """
    wanted: Set[str] = set(rules) if rules is not None else {"L2006", "L3020", "L3024", "L3021", "L3023", "L3022", "L3025", "L3026", "L3027", "L3028", "L3029", "L3030", "L3031", "L3032", "L3033", "L3034", "L3035", "L3036", "L3037"}
    # Compute file-level suppressions and respect them for fixers (cheap guardrail)
    suppressed_file: Set[str] = set()
    try:
        from .linter import preprocess_source as _pre, compute_suppressions as _cs
        # Optionally use precomputed cleaned source, suppressions, and lead_blank offset
        cleaned = None
        disable_on_line = None
        disable_next = None
        file_disable = set()
        lead_blank = 0
        if _precomputed and isinstance(_precomputed, tuple) and len(_precomputed) >= 5:
            try:
                cleaned = _precomputed[0]
                disable_on_line = _precomputed[1]
                disable_next = _precomputed[2]
                file_disable = set(_precomputed[3] or set())
                lead_blank = int(_precomputed[4] or 0)
            except Exception:
                cleaned = None
                disable_on_line = None
                disable_next = None
                file_disable = set()
                lead_blank = 0
        if cleaned is None or disable_on_line is None or disable_next is None:
            # Compute offset: number of leading blank lines in original src
            lead_blank = 0
            for ch in src:
                if ch == '\n':
                    lead_blank += 1
                    continue
                if ch == '\r':
                    # ignore CR in CRLF sequences; count only LF as line boundary
                    continue
                break
            cleaned = _pre(src)
            disable_on_line, disable_next, file_disable = _cs(cleaned)
        # Determine disable-next mode: 'code' (default) or 'physical'
        mode = (disable_next_mode or 'code').lower()
        if mode not in ('code', 'physical'):
            mode = 'code'
        # Build effective disable-next map based on mode
        dne_eff: Dict[int, Set[str]] = {}
        clines = cleaned.splitlines()
        total = len(clines)
        for nline, codes in (disable_next or {}).items():
            # Start at the immediate next physical line (line after directive)
            j = nline + 1
            if mode == 'physical':
                # Map to immediate next physical line (even if blank/comment)
                if 1 <= j <= total:
                    prev = dne_eff.get(j)
                    dne_eff[j] = (prev | codes) if prev else set(codes)
                continue
            # mode == 'code': advance to next code-bearing line
            while j <= total:
                ln = clines[j - 1] if (1 <= j <= total) else ""
                if (ln.strip() != "") and (not ln.lstrip().startswith('#')):
                    prev = dne_eff.get(j)
                    dne_eff[j] = (prev | codes) if prev else set(codes)
                    break
                j += 1
        suppressed_file = set(file_disable)
        _set_current_suppressions(disable_on_line, disable_next, line_offset=lead_blank, disable_next_effective=dne_eff)
    except Exception:
        suppressed_file = set()
    # If file disables 'all', do nothing
    if 'all' in suppressed_file:
        _set_current_suppressions({}, {}, line_offset=0)
        return (src, False)
    # Expand simple macro aliases if present (CLI --fix-rules or el.toml may include them)
    if rules is not None:
        MACROS: dict[str, Set[str]] = {
            "@empty-branches": {"L3033", "L3034", "L3035", "L3036", "L3037"},
            "@all-parens-and-branches": {"L3026", "L3027", "L3028", "L3029", "L3030", "L3031", "L3033", "L3034", "L3035", "L3036", "L3037"},
            "@redundant-parens": {"L3026", "L3027", "L3028", "L3029", "L3030", "L3031"},
            # A small, safe style starter set: redundant bool compare, literal-only expr, double negation, redundant pass
            "@style-basics": {"L3020", "L3023", "L3025", "L3032"},
            # Mirrors the default safe fixer set when no --fix-rules is provided
            "@safe-default-fixes": {"L2006", "L3020", "L3024", "L3021", "L3023", "L3022", "L3025", "L3026", "L3027", "L3028", "L3029", "L3030", "L3031", "L3032", "L3033", "L3034", "L3035", "L3036", "L3037"},
        }
        # Collect expansions while iterating over a stable list
        to_add: Set[str] = set()
        to_discard: Set[str] = set()
        for r in list(wanted):
            if r.startswith('@'):
                expansion = MACROS.get(r)
                # Unknown macros are ignored (silently discarded)
                to_discard.add(r)
                if expansion:
                    to_add |= expansion
        if to_discard:
            wanted -= to_discard
        if to_add:
            wanted |= to_add
    changed_any = False
    if ("L2006" in wanted) and ("L2006" not in suppressed_file):
        src, ch = _fix_unused_imports(src)
        changed_any = changed_any or ch
    if ("L3020" in wanted) and ("L3020" not in suppressed_file):
        src, ch = _fix_redundant_bool(src)
        changed_any = changed_any or ch
    if ("L3024" in wanted) and ("L3024" not in suppressed_file):
        src, ch = _fix_return_bool_if(src)
        changed_any = changed_any or ch
    if ("L3021" in wanted) and ("L3021" not in suppressed_file):
        src, ch = _fix_unnecessary_else(src)
        changed_any = changed_any or ch
    if ("L3023" in wanted) and ("L3023" not in suppressed_file):
        src, ch = _fix_useless_exprstmt(src)
        changed_any = changed_any or ch
    if ("L3022" in wanted) and ("L3022" not in suppressed_file):
        src, ch = _fix_dead_store_adjacent(src)
        changed_any = changed_any or ch
    if ("L3025" in wanted) and ("L3025" not in suppressed_file):
        src, ch = _fix_double_negation(src)
        changed_any = changed_any or ch
    if ("L3026" in wanted) and ("L3026" not in suppressed_file):
        src, ch = _fix_redundant_parens_if(src)
        changed_any = changed_any or ch
    if ("L3027" in wanted) and ("L3027" not in suppressed_file):
        src, ch = _fix_redundant_parens_while(src)
        changed_any = changed_any or ch
    if ("L3028" in wanted) and ("L3028" not in suppressed_file):
        src, ch = _fix_redundant_parens_return(src)
        changed_any = changed_any or ch
    if ("L3029" in wanted) and ("L3029" not in suppressed_file):
        src, ch = _fix_redundant_parens_assign(src)
        changed_any = changed_any or ch
    if ("L3030" in wanted) and ("L3030" not in suppressed_file):
        src, ch = _fix_redundant_parens_for(src)
        changed_any = changed_any or ch
    if ("L3031" in wanted) and ("L3031" not in suppressed_file):
        src, ch = _fix_redundant_parens_with(src)
        changed_any = changed_any or ch
    if ("L3032" in wanted) and ("L3032" not in suppressed_file):
        src, ch = _fix_redundant_pass(src)
        changed_any = changed_any or ch
    if ("L3033" in wanted) and ("L3033" not in suppressed_file):
        src, ch = _fix_empty_else_block(src)
        changed_any = changed_any or ch
    if ("L3035" in wanted) and ("L3035" not in suppressed_file):
        src, ch = _fix_empty_finally_block(src)
        changed_any = changed_any or ch
    if ("L3034" in wanted) and ("L3034" not in suppressed_file):
        src, ch = _fix_empty_except_block(src)
        changed_any = changed_any or ch
    if ("L3036" in wanted) and ("L3036" not in suppressed_file):
        src, ch = _fix_empty_try_else_block(src)
        changed_any = changed_any or ch
    if ("L3037" in wanted) and ("L3037" not in suppressed_file):
        src, ch = _fix_empty_elif_block(src)
        changed_any = changed_any or ch
    # Clear suppression context before returning
    _set_current_suppressions({}, {}, line_offset=0, disable_next_effective={})
    return src, changed_any
