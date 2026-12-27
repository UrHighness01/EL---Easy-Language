# Pure EL text_extra module
# Additional text/string utilities beyond the basic text module

def find_from_pos(s, substr, start):
    if start < 0:
        start = 0
    if start >= len(s):
        return -1

    if len(substr) == 0:
        return start

    slen = len(s)
    sublen = len(substr)
    max_pos = slen - sublen

    i = start
    while i <= max_pos:
        found = true
        j = 0
        while j < sublen:
            if s[i + j] != substr[j]:
                found = false
                break
            j = j + 1

        if found:
            return i
        i = i + 1

    return -1

def rfind_str(s, substr):
    if len(substr) == 0:
        return len(s)

    last_idx = -1
    start = 0

    while true:
        idx = find_from_pos(s, substr, start)
        if idx == -1:
            break
        last_idx = idx
        start = idx + 1

    return last_idx

def center(s, width, fillchar):
    if not fillchar:
        fillchar = " "

    slen = len(s)
    if slen >= width:
        return s

    total_padding = width - slen
    left_padding = total_padding // 2
    if total_padding % 2 == 1 and width % 2 == 1:  # match CPython's str.center bias: extra pad goes left when margin and width are both odd
        left_padding = left_padding + 1
    right_padding = total_padding - left_padding

    result = ""
    i = 0
    while i < left_padding:
        result = result + fillchar
        i = i + 1

    result = result + s

    i = 0
    while i < right_padding:
        result = result + fillchar
        i = i + 1

    return result

def ljust(s, width, fillchar):
    if not fillchar:
        fillchar = " "

    slen = len(s)
    if slen >= width:
        return s

    result = s
    i = slen
    while i < width:
        result = result + fillchar
        i = i + 1

    return result

def rjust(s, width, fillchar):
    if not fillchar:
        fillchar = " "

    slen = len(s)
    if slen >= width:
        return s

    result = ""
    i = slen
    while i < width:
        result = result + fillchar
        i = i + 1

    return result + s

def zfill(s, width):
    if len(s) >= width:
        return s

    if len(s) > 0 and (s[0] == "+" or s[0] == "-"):
        sign = s[0]
        rest = s[1:]
        zeros = ""
        i = len(s)
        while i < width:
            zeros = zeros + "0"
            i = i + 1
        return sign + zeros + rest

    result = ""
    i = len(s)
    while i < width:
        result = result + "0"
        i = i + 1
    return result + s

def expandtabs(s, tabsize=8):
    result = ""
    col = 0
    i = 0

    while i < len(s):
        char = s[i]
        if char == "\t":
            if tabsize <= 0:
                spaces_needed = 0
            else:
                spaces_needed = tabsize - (col % tabsize)
            j = 0
            while j < spaces_needed:
                result = result + " "
                j = j + 1
            col = col + spaces_needed
        else:
            result = result + char
            if char == "\n" or char == "\r":
                col = 0
            else:
                col = col + 1
        i = i + 1

    return result

def partition(s, sep):
    idx = find(s, sep)
    if idx == -1:
        return [s, "", ""]

    before = s[0:idx]
    after = s[idx + len(sep):]
    return [before, sep, after]

def rpartition(s, sep):
    idx = rfind_str(s, sep)
    if idx == -1:
        return ["", "", s]

    before = s[0:idx]
    after = s[idx + len(sep):]
    return [before, sep, after]

def removeprefix(s, prefix):
    if startswith(s, prefix):
        return s[len(prefix):]
    return s

def removesuffix(s, suffix):
    if endswith(s, suffix):
        return s[0:len(s) - len(suffix)]
    return s

def count_substr(s, substr):
    if len(substr) == 0:
        return 0

    count = 0
    start = 0

    while true:
        idx = find_from_pos(s, substr, start)
        if idx == -1:
            break
        count = count + 1
        start = idx + len(substr)

    return count

def reverse_str(s):
    result = ""
    i = len(s) - 1
    while i >= 0:
        result = result + s[i]
        i = i - 1
    return result

def is_palindrome(s):
    slen = len(s)
    i = 0
    while i < slen // 2:
        if s[i] != s[slen - 1 - i]:
            return false
        i = i + 1
    return true

def title_case(s):
    result = ""
    prev_space = true
    i = 0

    while i < len(s):
        char = s[i]

        if char == " " or char == "\t" or char == "\n":
            result = result + char
            prev_space = true
        elif prev_space:
            result = result + upper(char)
            prev_space = false
        else:
            result = result + lower(char)
        i = i + 1

    return result

def swap_case(s):
    result = ""
    i = 0
    while i < len(s):
        char = s[i]
        if char == upper(char) and char != lower(char):
            result = result + lower(char)
        elif char == lower(char) and char != upper(char):
            result = result + upper(char)
        else:
            result = result + char
        i = i + 1
    return result

def truncate(s, maxlen, suffix="..."):
    if suffix == null:
        suffix = "..."

    if len(s) <= maxlen:
        return s

    truncated_len = maxlen - len(suffix)
    if truncated_len < 0:
        truncated_len = 0

    return s[0:truncated_len] + suffix

def wrap_text(text, width):
    words = split(text, " ")
    lines = []
    current_line = ""

    i = 0
    while i < len(words):
        word = words[i]

        if current_line == "":
            current_line = word
        elif len(current_line) + 1 + len(word) <= width:
            current_line = current_line + " " + word
        else:
            lines = append(lines, current_line)
            current_line = word

        i = i + 1

    if current_line != "":
        lines = append(lines, current_line)

    return lines

def levenshtein_distance(s1, s2):
    len1 = len(s1)
    len2 = len(s2)

    if len1 == 0:
        return len2
    if len2 == 0:
        return len1

    prev_row = []
    i = 0
    while i <= len2:
        prev_row = append(prev_row, i)
        i = i + 1

    i = 0
    while i < len1:
        current_row = [i + 1]
        j = 0
        while j < len2:
            if s1[i] == s2[j]:
                cost = 0
            else:
                cost = 1

            delete_cost = prev_row[j + 1] + 1
            insert_cost = current_row[j] + 1
            replace_cost = prev_row[j] + cost

            min_cost = delete_cost
            if insert_cost < min_cost:
                min_cost = insert_cost
            if replace_cost < min_cost:
                min_cost = replace_cost

            current_row = append(current_row, min_cost)
            j = j + 1

        prev_row = current_row
        i = i + 1

    return prev_row[len2]
