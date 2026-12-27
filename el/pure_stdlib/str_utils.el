# Pure EL String Utilities Module

def reverse(s):
    result = ""
    i = len(s) - 1
    while i >= 0:
        result = result + s[i]
        i = i - 1
    return result

def is_palindrome(s):
    return s == reverse(s)

def count_words(s):
    words = split(str(s), " ")
    count = 0
    i = 0
    while i < len(words):
        if words[i] != "":
            count = count + 1
        i = i + 1
    return count

def truncate(s, max_len, suffix="..."):
    max_len = int(max_len)
    if len(s) <= max_len:
        return s
    if max_len <= 0:
        return ""
    if len(suffix) >= max_len:
        return suffix[0:max_len]
    return s[0:max_len - len(suffix)] + suffix

def swap_case(s):
    result = ""
    i = 0
    while i < len(s):
        c = s[i]
        if c >= "a" and c <= "z":
            result = result + chr(ord(c) - 32)
        elif c >= "A" and c <= "Z":
            result = result + chr(ord(c) + 32)
        else:
            result = result + c
        i = i + 1
    return result

def capitalize(s):
    if len(s) == 0:
        return s
    first = s[0]
    if first >= "a" and first <= "z":
        first = chr(ord(first) - 32)
    return first + s[1:]

def to_camel_case(s):
    words = split(s, " ")
    result = words[0]
    i = 1
    while i < len(words):
        result = result + capitalize(words[i])
        i = i + 1
    return result

def to_snake_case(s):
    result = ""
    i = 0
    while i < len(s):
        c = s[i]
        if c >= "A" and c <= "Z":
            if i > 0:
                result = result + "_"
            result = result + chr(ord(c) + 32)
        else:
            result = result + c
        i = i + 1
    return result

def mask(s, visible=4, char="*"):
    if len(s) <= int(visible):
        return s
    prefix = s[len(s) - int(visible):]
    masked = ""
    i = 0
    while i < len(s) - int(visible):
        masked = masked + char
        i = i + 1
    return masked + prefix
