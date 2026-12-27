# Pure EL Lexer/Token module — simple lexer utilities

def tokenize(text, delimiters=" "):
    tokens = []
    current = ""
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in delimiters:
            if current != "":
                tokens = append(tokens, current)
                current = ""
        else:
            current = current + ch
        i = i + 1
    if current != "":
        tokens = append(tokens, current)
    return tokens

def is_identifier(s):
    if len(s) == 0:
        return false
    c = s[0]
    if not ((c >= "a" and c <= "z") or (c >= "A" and c <= "Z") or c == "_"):
        return false
    i = 1
    while i < len(s):
        c = s[i]
        if not ((c >= "a" and c <= "z") or (c >= "A" and c <= "Z") or (c >= "0" and c <= "9") or c == "_"):
            return false
        i = i + 1
    return true

def is_number(s):
    if len(s) == 0:
        return false
    i = 0
    if s[i] == "-":
        i = i + 1
    has_dot = false
    has_digit = false
    while i < len(s):
        if s[i] == "." and not has_dot:
            has_dot = true
        elif s[i] < "0" or s[i] > "9":
            return false
        else:
            has_digit = true
        i = i + 1
    return has_digit

def split_lines(text):
    return splitlines(text)
