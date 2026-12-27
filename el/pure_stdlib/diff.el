# Pure EL Diff/Patch Module
# Text diff and patch utilities without Python FFI
#
# API:
#   diff.lines(text) -> list of lines
#   diff.unified_diff(a, b, context=3) -> unified diff string
#   diff.patch(original, diff_text) -> patched string
#   diff.ndiff(a, b) -> character-level diff
#   diff.similarity(a, b) -> 0.0 to 1.0 similarity ratio

def lines(text):
    return splitlines(str(text))

def _find_lcs(a, b):
    # Longest common subsequence - returns LCS string
    m = len(a)
    n = len(b)
    # Build DP table
    dp = []
    i = 0
    while i <= m:
        row = []
        j = 0
        while j <= n:
            row = append(row, 0)
            j = j + 1
        dp = append(dp, row)
        i = i + 1

    i = 1
    while i <= m:
        j = 1
        while j <= n:
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                if dp[i - 1][j] > dp[i][j - 1]:
                    dp[i][j] = dp[i - 1][j]
                else:
                    dp[i][j] = dp[i][j - 1]
            j = j + 1
        i = i + 1

    # Backtrack
    result = ""
    i = m
    j = n
    while i > 0 and j > 0:
        if a[i - 1] == b[j - 1]:
            result = a[i - 1] + result
            i = i - 1
            j = j - 1
        elif dp[i - 1][j] > dp[i][j - 1]:
            i = i - 1
        else:
            j = j - 1
    return result

def lcs_length(a, b):
    m = len(a)
    n = len(b)
    dp = []
    i = 0
    while i <= m:
        row = []
        j = 0
        while j <= n:
            row = append(row, 0)
            j = j + 1
        dp = append(dp, row)
        i = i + 1

    i = 1
    while i <= m:
        j = 1
        while j <= n:
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1
            else:
                if dp[i - 1][j] > dp[i][j - 1]:
                    dp[i][j] = dp[i - 1][j]
                else:
                    dp[i][j] = dp[i][j - 1]
            j = j + 1
        i = i + 1
    return dp[m][n]

def similarity(a, b):
    lcs_len = lcs_length(str(a), str(b))
    total = len(a) + len(b)
    if total == 0:
        return 1.0
    return (2.0 * lcs_len) / total

def unified_diff(a_text, b_text, context=3):
    a_lines = splitlines(str(a_text))
    b_lines = splitlines(str(b_text))
    result = "--- a\n+++ b\n"

    # Find changed regions
    m = len(a_lines)
    n = len(b_lines)
    changes = []
    i = 0
    while i < m or i < n:
        if i >= m:
            changes = append(changes, {"type": "add", "line": i, "text": b_lines[i]})
        elif i >= n:
            changes = append(changes, {"type": "del", "line": i, "text": a_lines[i]})
        elif a_lines[i] != b_lines[i]:
            changes = append(changes, {"type": "chg", "line": i, "a": a_lines[i], "b": b_lines[i]})
        i = i + 1

    if len(changes) == 0:
        return result + "(no changes)\n"

    # Simple hunk generation
    hunk_start = 0
    i = 0
    while i < len(changes):
        ch = changes[i]
        if i == 0 or ch["line"] > changes[i - 1]["line"] + context * 2:
            if i > 0:
                result = result + _format_hunk(a_lines, b_lines, changes, hunk_start, i, context)
            hunk_start = i
        i = i + 1
    result = result + _format_hunk(a_lines, b_lines, changes, hunk_start, len(changes), context)

    return result

def _format_hunk(a_lines, b_lines, changes, start, end, context):
    result = ""
    first = changes[start]["line"]
    last = changes[end - 1]["line"]

    ctx_a_start = first - context
    if ctx_a_start < 0:
        ctx_a_start = 0
    ctx_b_start = first - context
    if ctx_b_start < 0:
        ctx_b_start = 0

    ctx_a_end = last + context + 1
    if ctx_a_end > len(a_lines):
        ctx_a_end = len(a_lines)
    ctx_b_end = last + context + 1
    if ctx_b_end > len(b_lines):
        ctx_b_end = len(b_lines)

    a_count = ctx_a_end - ctx_a_start
    b_count = ctx_b_end - ctx_b_start
    result = "@@ -" + str(ctx_a_start + 1) + "," + str(a_count) + " +" + str(ctx_b_start + 1) + "," + str(b_count) + " @@\n"

    ci = start
    li = ctx_a_start
    while li < ctx_a_end or ci < end:
        if ci < end and changes[ci]["line"] == li:
            ch = changes[ci]
            if ch["type"] == "chg":
                result = result + "-" + ch["a"] + "\n"
                result = result + "+" + ch["b"] + "\n"
            elif ch["type"] == "del":
                result = result + "-" + ch["text"] + "\n"
            elif ch["type"] == "add":
                result = result + "+" + ch["text"] + "\n"
            ci = ci + 1
        else:
            if li < len(a_lines):
                result = result + " " + a_lines[li] + "\n"
        li = li + 1

    return result

def ndiff(a, b):
    sa = str(a)
    sb = str(b)
    result = ""
    i = 0
    while i < len(sa) or i < len(sb):
        if i >= len(sa):
            result = result + "+" + sb[i]
        elif i >= len(sb):
            result = result + "-" + sa[i]
        elif sa[i] == sb[i]:
            result = result + " " + sa[i]
        else:
            result = result + "-" + sa[i] + "+" + sb[i]
        i = i + 1
    return result

def patch(original, diff_text):
    lines_diff = splitlines(str(diff_text))
    result = []
    i = 0
    while i < len(lines_diff):
        line = lines_diff[i]
        # Skip --- and +++ lines
        if len(line) >= 3 and (line[0:3] == "---" or line[0:3] == "+++"):
            i = i + 1
            continue
        # Skip @@ lines
        if len(line) >= 2 and line[0:2] == "@@":
            i = i + 1
            continue
        if len(line) > 0 and line[0] == "-":
            i = i + 1
            continue
        if len(line) > 0 and line[0] == "+":
            result = append(result, line[1:])
        elif len(line) > 0 and line[0] == " ":
            result = append(result, line[1:])
        else:
            result = append(result, line)
        i = i + 1
    return join("\n", result)
