# Pure EL JSONPath Module — JSON query path parsing

def compile(path):
    expr = str(path)
    tokens = []
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch == "$":
            tokens = append(tokens, {"type": "root"})
        elif ch == ".":
            if i + 1 < len(expr):
                name = ""
                j = i + 1
                while j < len(expr) and expr[j] != "." and expr[j] != "[" and expr[j] != " ":
                    name = name + expr[j]
                    j = j + 1
                if name == "*":
                    # Dot-wildcard (e.g. "$.*") means the same thing as
                    # bracket-wildcard ("$[*]") - all values of the
                    # current object/array - but the "*" character was
                    # being collected as a literal child name instead of
                    # recognized as a wildcard token at all.
                    tokens = append(tokens, {"type": "wildcard"})
                    i = j - 1
                elif name != "":
                    tokens = append(tokens, {"type": "child", "name": name})
                    i = j - 1
        elif ch == "[":
            j = i + 1
            idx_str = ""
            while j < len(expr) and expr[j] != "]":
                idx_str = idx_str + expr[j]
                j = j + 1
            if idx_str != "":
                if isdigit(idx_str):
                    tokens = append(tokens, {"type": "index", "value": int(idx_str)})
                elif idx_str == "*":
                    tokens = append(tokens, {"type": "wildcard"})
                else:
                    # Bracket notation may quote the key, e.g. $['name']
                    # or $["name"] - strip the matching quotes so the
                    # child name used for lookup is the bare key, not the
                    # literal string including the quote characters.
                    name = idx_str
                    if len(name) >= 2 and ((name[0] == "'" and name[-1] == "'") or (name[0] == '"' and name[-1] == '"')):
                        name = name[1:len(name)-1]
                    tokens = append(tokens, {"type": "child", "name": name})
            i = j
        i = i + 1
    return tokens

def query(data, path):
    parts = compile(path)
    result = [_query(data, parts, 0)]
    return result

def _query(data, parts, pos):
    if pos >= len(parts):
        return data
    part = parts[pos]
    if part["type"] == "root":
        return _query(data, parts, pos + 1)
    if part["type"] == "child":
        name = part["name"]
        if type(data) == "dict" and name in data:
            return _query(data[name], parts, pos + 1)
        return null
    if part["type"] == "index":
        if type(data) == "list" and part["value"] < len(data):
            return _query(data[part["value"]], parts, pos + 1)
        return null
    if part["type"] == "wildcard":
        if type(data) == "list":
            results = []
            i = 0
            while i < len(data):
                v = _query(data[i], parts, pos + 1)
                if v != null:
                    results = append(results, v)
                i = i + 1
            return results
        if type(data) == "dict":
            # $.* on an object means "all of its values", same as on a
            # list - this used to only handle lists and returned null
            # for any dict, even though wildcard-over-object-values is a
            # core JSONPath feature.
            results = []
            for key in data:
                v = _query(data[key], parts, pos + 1)
                if v != null:
                    results = append(results, v)
            return results
        return null
    return null
