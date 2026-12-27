from text import lower, upper, join

IGNORECASE = 1
MULTILINE = 2
DOTALL = 4
VERBOSE = 8
ASCII = 16
LOCALE = 32

def _has_flag(flags, flag):
    return (flags % (flag * 2)) >= flag

def _combine_flags(f1, f2):
    result = 0
    all_flags = [IGNORECASE, MULTILINE, DOTALL, VERBOSE, ASCII, LOCALE]
    i = 0
    while i < len(all_flags):
        flag = all_flags[i]
        if _has_flag(f1, flag) or _has_flag(f2, flag):
            result = result + flag
        i = i + 1
    return result

def _char_matches(pat_char, str_char, flags):
    if pat_char == str_char:
        return true
    if _has_flag(flags, IGNORECASE):
        if lower(pat_char) == lower(str_char):
            return true
    return false

def _in_char_class(ch, class_chars, negated, flags):
    found = false
    i = 0
    while i < len(class_chars):
        cc = class_chars[i]
        if _char_matches(cc, ch, flags):
            found = true
            break
        i = i + 1
    if negated:
        return not found
    return found

def _expand_char_range(start_ch, end_ch):
    ascii_table = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~"
    result = []
    started = false
    finished = false
    i = 0
    while i < len(ascii_table):
        ch = ascii_table[i]
        if ch == start_ch:
            started = true
        if started and not finished:
            append(result, ch)
        if ch == end_ch:
            finished = true
            break
        i = i + 1
    return result

def _parse_char_class(pattern, pos):
    negated = false
    if pos < len(pattern) and pattern[pos] == '^':
        negated = true
        pos = pos + 1

    chars = []
    while pos < len(pattern) and pattern[pos] != ']':
        ch = pattern[pos]
        if pos + 2 < len(pattern) and pattern[pos + 1] == '-' and pattern[pos + 2] != ']':
            start_ch = ch
            end_ch = pattern[pos + 2]
            range_chars = _expand_char_range(start_ch, end_ch)
            i = 0
            while i < len(range_chars):
                append(chars, range_chars[i])
                i = i + 1
            pos = pos + 3
        else:
            append(chars, ch)
            pos = pos + 1

    if pos < len(pattern):
        pos = pos + 1

    return [chars, negated, pos]

def _match_at(pattern, string, pat_pos, str_pos, flags):
    groups = []

    while pat_pos < len(pattern):
        if str_pos > len(string):
            all_optional = true
            temp_pos = pat_pos
            while temp_pos < len(pattern):
                ch = pattern[temp_pos]
                if ch == '*' or ch == '?':
                    temp_pos = temp_pos + 1
                elif ch == '$':
                    temp_pos = temp_pos + 1
                else:
                    all_optional = false
                    break
                temp_pos = temp_pos + 1
            if all_optional:
                return [true, str_pos, groups]
            return [false, str_pos, groups]

        pat_ch = pattern[pat_pos]

        if pat_ch == '^':
            if str_pos != 0:
                return [false, str_pos, groups]
            pat_pos = pat_pos + 1
            continue

        if pat_ch == '$':
            if str_pos == len(string):
                return [true, str_pos, groups]
            return [false, str_pos, groups]

        # A backslash followed by any char is a literal escape (e.g. "\."
        # matches a literal dot instead of the wildcard) - without this,
        # regex.escape()'s output (which backslash-escapes special chars)
        # can never actually match the text it was escaped from, since
        # the matcher would require a literal backslash in the input.
        is_literal = false
        lit_ch = pat_ch
        escape_width = 1
        if pat_ch == '\\' and pat_pos + 1 < len(pattern):
            is_literal = true
            lit_ch = pattern[pat_pos + 1]
            escape_width = 2

        next_ch = null
        next_pos_offset = escape_width + 1
        class_chars = []
        class_negated = false

        if is_literal:
            if pat_pos + escape_width < len(pattern):
                next_ch = pattern[pat_pos + escape_width]
            else:
                next_ch = null
        elif pat_ch == '[':
            class_result = _parse_char_class(pattern, pat_pos + 1)
            class_chars = class_result[0]
            class_negated = class_result[1]
            class_end_pos = class_result[2]
            if class_end_pos < len(pattern):
                next_ch = pattern[class_end_pos]
                next_pos_offset = class_end_pos - pat_pos + 1
            else:
                next_ch = null
        elif pat_pos + 1 < len(pattern):
            next_ch = pattern[pat_pos + 1]

        if next_ch == '*':
            max_match_pos = str_pos
            while max_match_pos < len(string):
                if not is_literal and pat_ch == '.':
                    if not _has_flag(flags, DOTALL) and string[max_match_pos] == '\n':
                        break
                    max_match_pos = max_match_pos + 1
                elif not is_literal and pat_ch == '[':
                    if not _in_char_class(string[max_match_pos], class_chars, class_negated, flags):
                        break
                    max_match_pos = max_match_pos + 1
                elif _char_matches(lit_ch, string[max_match_pos], flags):
                    max_match_pos = max_match_pos + 1
                else:
                    break

            while max_match_pos >= str_pos:
                result = _match_at(pattern, string, pat_pos + next_pos_offset, max_match_pos, flags)
                if result[0]:
                    return result
                max_match_pos = max_match_pos - 1

            return [false, str_pos, groups]

        if next_ch == '+':
            matched_once = false
            max_match_pos = str_pos
            while max_match_pos < len(string):
                matched_here = false
                if not is_literal and pat_ch == '.':
                    if not _has_flag(flags, DOTALL) and string[max_match_pos] == '\n':
                        break
                    max_match_pos = max_match_pos + 1
                    matched_here = true
                elif not is_literal and pat_ch == '[':
                    if not _in_char_class(string[max_match_pos], class_chars, class_negated, flags):
                        break
                    max_match_pos = max_match_pos + 1
                    matched_here = true
                elif _char_matches(lit_ch, string[max_match_pos], flags):
                    max_match_pos = max_match_pos + 1
                    matched_here = true
                else:
                    break
                if matched_here:
                    matched_once = true

            if not matched_once:
                return [false, str_pos, groups]

            while max_match_pos >= str_pos:
                if max_match_pos > str_pos:
                    result = _match_at(pattern, string, pat_pos + next_pos_offset, max_match_pos, flags)
                    if result[0]:
                        return result
                max_match_pos = max_match_pos - 1

            return [false, str_pos, groups]

        if next_ch == '?':
            # Greedy: like Python's re, try consuming one character first
            # and only fall back to the zero-width match if that fails
            # (the reverse order silently turns `?` lazy, which makes
            # `fullmatch("a?", "a")` wrongly report a zero-length match
            # instead of consuming the "a").
            if str_pos < len(string):
                if not is_literal and pat_ch == '.':
                    if _has_flag(flags, DOTALL) or string[str_pos] != '\n':
                        result = _match_at(pattern, string, pat_pos + next_pos_offset, str_pos + 1, flags)
                        if result[0]:
                            return result
                elif not is_literal and pat_ch == '[':
                    if _in_char_class(string[str_pos], class_chars, class_negated, flags):
                        result = _match_at(pattern, string, pat_pos + next_pos_offset, str_pos + 1, flags)
                        if result[0]:
                            return result
                elif _char_matches(lit_ch, string[str_pos], flags):
                    result = _match_at(pattern, string, pat_pos + next_pos_offset, str_pos + 1, flags)
                    if result[0]:
                        return result
            result = _match_at(pattern, string, pat_pos + next_pos_offset, str_pos, flags)
            if result[0]:
                return result
            return [false, str_pos, groups]

        if pat_ch == '[':
            if str_pos >= len(string):
                return [false, str_pos, groups]
            class_result = _parse_char_class(pattern, pat_pos + 1)
            chars = class_result[0]
            negated = class_result[1]
            new_pat_pos = class_result[2]
            if _in_char_class(string[str_pos], chars, negated, flags):
                pat_pos = new_pat_pos
                str_pos = str_pos + 1
                continue
            return [false, str_pos, groups]

        if pat_ch == '.':
            if str_pos >= len(string):
                return [false, str_pos, groups]
            if not _has_flag(flags, DOTALL) and string[str_pos] == '\n':
                return [false, str_pos, groups]
            str_pos = str_pos + 1
            pat_pos = pat_pos + 1
            continue

        if str_pos >= len(string):
            return [false, str_pos, groups]

        if _char_matches(lit_ch, string[str_pos], flags):
            str_pos = str_pos + 1
            pat_pos = pat_pos + escape_width
        else:
            return [false, str_pos, groups]

    return [true, str_pos, groups]

def compile(pattern, flags=0):
    p = {}
    p["pattern"] = str(pattern)
    p["flags"] = int(flags)
    return p

def _make_match(matched, string, start, end, groups):
    if not matched:
        return null
    match_obj = {}
    match_obj["string"] = string
    match_obj["start"] = start
    match_obj["end"] = end
    match_obj["groups"] = groups
    match_obj["matched_text"] = string[start:end]
    return match_obj

def rematch(pattern, string, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    result = _match_at(str(pat), str(string), 0, 0, f)
    return _make_match(result[0], str(string), 0, result[1], result[2])

def fullmatch(pattern, string, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    result = _match_at(str(pat), str(string), 0, 0, f)
    if result[0] and result[1] == len(str(string)):
        return _make_match(true, str(string), 0, result[1], result[2])
    return null

def search(pattern, string, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)

    pos = 0
    while pos <= len(s):
        result = _match_at(p, s, 0, pos, f)
        if result[0]:
            return _make_match(true, s, pos, result[1], result[2])
        pos = pos + 1

    return null

def finditer(pattern, string, flags=0):
    # Python's re.finditer: iterate Match objects for every
    # non-overlapping match (returned as a list here).
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)
    results = []
    pos = 0
    while pos <= len(s):
        result = _match_at(p, s, 0, pos, f)
        if result[0]:
            results = append(results, _make_match(true, s, pos, result[1], result[2]))
            if result[1] > pos:
                pos = result[1]
            else:
                pos = pos + 1
        else:
            pos = pos + 1
    return results

def findall(pattern, string, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)
    matches = []
    pos = 0

    while pos <= len(s):
        result = _match_at(p, s, 0, pos, f)
        if result[0]:
            matched_text = s[pos:result[1]]
            append(matches, matched_text)
            if result[1] > pos:
                pos = result[1]
            else:
                pos = pos + 1
        else:
            pos = pos + 1

    return matches

def split(pattern, string, maxsplit=0, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)
    parts = []
    pos = 0
    splits = 0

    search_pos = 0
    while search_pos <= len(s):
        if maxsplit > 0 and splits >= maxsplit:
            break

        result = _match_at(p, s, 0, search_pos, f)
        if result[0] and result[1] > search_pos:
            part = s[pos:search_pos]
            append(parts, part)
            pos = result[1]
            search_pos = result[1]
            splits = splits + 1
        else:
            search_pos = search_pos + 1

    if pos <= len(s):
        append(parts, s[pos:])

    return parts

def sub(pattern, repl, string, count=0, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)
    r = str(repl)
    result_parts = []
    pos = 0
    replacements = 0

    search_pos = 0
    while search_pos <= len(s):
        if count > 0 and replacements >= count:
            break

        match_result = _match_at(p, s, 0, search_pos, f)
        if match_result[0] and match_result[1] > search_pos:
            before = s[pos:search_pos]
            append(result_parts, before)
            append(result_parts, r)
            pos = match_result[1]
            search_pos = match_result[1]
            replacements = replacements + 1
        else:
            search_pos = search_pos + 1

    if pos <= len(s):
        append(result_parts, s[pos:])

    return join(result_parts, "")

def subn(pattern, repl, string, count=0, flags=0):
    pat = pattern
    f = int(flags)
    if pattern != null and type(pattern) == "dict" and "pattern" in pattern:
        pat = pattern["pattern"]
        f = _combine_flags(f, pattern["flags"])

    s = str(string)
    p = str(pat)
    r = str(repl)
    result_parts = []
    pos = 0
    replacements = 0

    search_pos = 0
    while search_pos <= len(s):
        if count > 0 and replacements >= count:
            break

        match_result = _match_at(p, s, 0, search_pos, f)
        if match_result[0] and match_result[1] > search_pos:
            before = s[pos:search_pos]
            append(result_parts, before)
            append(result_parts, r)
            pos = match_result[1]
            search_pos = match_result[1]
            replacements = replacements + 1
        else:
            search_pos = search_pos + 1

    if pos <= len(s):
        append(result_parts, s[pos:])

    return [join(result_parts, ""), replacements]

def escape(pattern):
    s = str(pattern)
    special = ".*+?[](){}^$|\\"
    result = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in special:
            append(result, "\\")
        append(result, ch)
        i = i + 1
    return join(result, "")

__all__ = ['IGNORECASE', 'MULTILINE', 'DOTALL', 'VERBOSE', 'ASCII', 'LOCALE', 'compile', 'rematch', 'match', 'fullmatch', 'search', 'findall', 'finditer', 'split', 'sub', 'subn', 'escape']

def match(pattern, string, flags=0):
    # Python's re module spells this `match` (rematch above predates the
    # parser accepting `def match(...)` - a plain `match = rematch`
    # assignment at statement start still parses as a match statement,
    # so this is a thin def wrapper instead).
    return rematch(pattern, string, flags)
