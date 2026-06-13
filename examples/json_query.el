# json_query.el — A jq-like JSON query tool written entirely in EL
# Demonstrates: json, argparse, sys, pure_itertools
#
# Usage:
#   el json_query.el --input data.json --query ".name"
#   el json_query.el --input data.json --query ".users[0].email"
#   el json_query.el --input data.json --query ".users[].name"
#   el json_query.el --stdin --query ".items | length"
#   el json_query.el --input data.json --compact

import json
import argparse
import sys

# ---------------------------------------------------------------------------
# Query path parser
# ---------------------------------------------------------------------------

def tokenize_path(path):
    # Tokenize a dot-path like ".users[0].name"
    tokens = []
    i = 0
    n = len(path)
    while i < n:
        ch = path[i]
        if ch == ".":
            i = i + 1
            if i < n and path[i] == ".":
                # ".." — descent (future feature)
                tokens = tokens + [{"type": "descent"}]
                i = i + 1
            # else dot just separates keys, nothing to add
        elif ch == "[":
            i = i + 1
            j = i
            while j < n and path[j] != "]":
                j = j + 1
            idx_str = path[i:j]
            if idx_str == "":
                tokens = tokens + [{"type": "iter"}]
            elif idx_str[0] == "\"" or idx_str[0] == "'":
                # String key
                key = idx_str[1:len(idx_str)-1]
                tokens = tokens + [{"type": "key", "value": key}]
            else:
                try:
                    idx = int(idx_str)
                    tokens = tokens + [{"type": "index", "value": idx}]
                except:
                    tokens = tokens + [{"type": "key", "value": idx_str}]
            i = j + 1
        elif ch == " " or ch == "|":
            i = i + 1  # skip pipes and spaces (simple mode)
        else:
            # Collect key name
            j = i
            while j < n and path[j] not in [".", "[", " ", "|"]:
                j = j + 1
            word = path[i:j]
            if word == "length":
                tokens = tokens + [{"type": "length"}]
            elif word == "keys":
                tokens = tokens + [{"type": "keys"}]
            elif word == "values":
                tokens = tokens + [{"type": "values"}]
            elif word == "type":
                tokens = tokens + [{"type": "type_fn"}]
            elif word == "not":
                tokens = tokens + [{"type": "not_fn"}]
            elif word == "sort":
                tokens = tokens + [{"type": "sort_fn"}]
            elif word == "unique":
                tokens = tokens + [{"type": "unique_fn"}]
            elif word == "reverse":
                tokens = tokens + [{"type": "reverse_fn"}]
            elif word == "flatten":
                tokens = tokens + [{"type": "flatten_fn"}]
            elif word == "first":
                tokens = tokens + [{"type": "first_fn"}]
            elif word == "last":
                tokens = tokens + [{"type": "last_fn"}]
            elif len(word) > 0:
                tokens = tokens + [{"type": "key", "value": word}]
            i = j
    return tokens

# ---------------------------------------------------------------------------
# Query evaluator
# ---------------------------------------------------------------------------

def el_type_name(v):
    if v == null:
        return "null"
    if type(v) == "bool":
        return "boolean"
    if type(v) == "int" or type(v) == "float":
        return "number"
    if type(v) == "str":
        return "string"
    if type(v) == "list":
        return "array"
    if type(v) == "dict":
        return "object"
    return "unknown"

def el_sort_list(lst):
    # Simple insertion sort for JSON-comparable values
    result = list(lst)
    n = len(result)
    i = 1
    while i < n:
        key = result[i]
        j = i - 1
        while j >= 0 and str(result[j]) > str(key):
            result[j+1] = result[j]
            j = j - 1
        result[j+1] = key
        i = i + 1
    return result

def el_unique(lst):
    seen = []
    result = []
    for item in lst:
        s = str(item)
        if s not in seen:
            seen = seen + [s]
            result = result + [item]
    return result

def el_flatten(lst):
    result = []
    for item in lst:
        if type(item) == "list":
            result = result + el_flatten(item)
        else:
            result = result + [item]
    return result

def apply_token(data, token):
    t = token["type"]
    if t == "key":
        key = token["value"]
        if type(data) == "dict":
            return data.get(key, null)
        elif type(data) == "list":
            # Apply to each element
            results = []
            for item in data:
                if type(item) == "dict":
                    results = results + [item.get(key, null)]
                else:
                    results = results + [null]
            return results
        return null
    elif t == "index":
        idx = token["value"]
        if type(data) == "list":
            if idx < 0:
                idx = len(data) + idx
            if 0 <= idx and idx < len(data):
                return data[idx]
        return null
    elif t == "iter":
        # Iterate: return list of all values
        if type(data) == "list":
            return data
        elif type(data) == "dict":
            result = []
            for k in data:
                result = result + [data[k]]
            return result
        return [data]
    elif t == "length":
        if data == null:
            return 0
        if type(data) == "list" or type(data) == "dict" or type(data) == "str":
            return len(data)
        return 0
    elif t == "keys":
        if type(data) == "dict":
            keys = []
            for k in data:
                keys = keys + [k]
            return keys
        elif type(data) == "list":
            keys = []
            i = 0
            while i < len(data):
                keys = keys + [i]
                i = i + 1
            return keys
        return null
    elif t == "values":
        if type(data) == "dict":
            vals = []
            for k in data:
                vals = vals + [data[k]]
            return vals
        elif type(data) == "list":
            return data
        return null
    elif t == "type_fn":
        return el_type_name(data)
    elif t == "not_fn":
        return not data
    elif t == "sort_fn":
        if type(data) == "list":
            return el_sort_list(data)
        return data
    elif t == "unique_fn":
        if type(data) == "list":
            return el_unique(data)
        return data
    elif t == "reverse_fn":
        if type(data) == "list":
            n = len(data)
            result = []
            i = n - 1
            while i >= 0:
                result = result + [data[i]]
                i = i - 1
            return result
        if type(data) == "str":
            n = len(data)
            result = ""
            i = n - 1
            while i >= 0:
                result = result + data[i]
                i = i - 1
            return result
        return data
    elif t == "flatten_fn":
        if type(data) == "list":
            return el_flatten(data)
        return data
    elif t == "first_fn":
        if type(data) == "list" and len(data) > 0:
            return data[0]
        return null
    elif t == "last_fn":
        if type(data) == "list" and len(data) > 0:
            return data[len(data) - 1]
        return null
    return data

def query(data, path):
    if path == "." or path == "":
        return data
    tokens = tokenize_path(path)
    result = data
    for token in tokens:
        result = apply_token(result, token)
    return result

# ---------------------------------------------------------------------------
# Multiple query results
# ---------------------------------------------------------------------------

def query_all(data, path):
    # Returns a list of results (for iter queries that fan out)
    result = query(data, path)
    if type(result) == "list" and "|" in path:
        return result
    return [result]

# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

def print_value(value, compact, raw_strings):
    if value == null:
        print("null")
    elif type(value) == "str" and raw_strings:
        print(value)
    elif compact:
        print(json.dumps(value))
    else:
        print(json.dumps(value, indent=2))

# ---------------------------------------------------------------------------
# Recursive multi-query: support comma-separated queries
# ---------------------------------------------------------------------------

def run_queries(data, queries, compact, raw_strings):
    for q in queries:
        q = q.strip()
        if q == "":
            continue
        result = query(data, q)
        print_value(result, compact, raw_strings)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("jq", "EL JSON query tool (jq-like)")
    argparse.add_argument(parser, "--input", help="Input JSON file (default: stdin)")
    argparse.add_argument(parser, "--query", default=".", help="Query path (e.g. .name, .users[0].email)")
    argparse.add_flag(parser, "--compact", help="Compact output")
    argparse.add_flag(parser, "--raw-output", help="Output strings without quotes")
    argparse.add_flag(parser, "--stdin", help="Read JSON from stdin")
    argparse.add_flag(parser, "--null-input", help="Use null as input (for constructing JSON)")

    args = argparse.parse_args(parser)
    input_file = argparse.get(args, "input")
    query_str = argparse.get(args, "query", ".")
    compact = argparse.get(args, "compact", false)
    raw_output = argparse.get(args, "raw_output", false)
    from_stdin = argparse.get(args, "stdin", false)
    null_input = argparse.get(args, "null_input", false)

    # Load data
    if null_input:
        data = null
    elif input_file != null:
        try:
            text = open(input_file).read()
            data = json.loads(text)
        except:
            print("Error: could not read or parse: " + input_file)
            return
    elif from_stdin:
        # Read stdin lines
        lines = []
        for line in sys.stdin:
            lines = lines + [line]
        text = lines.join("")
        data = json.loads(text)
    else:
        print("Error: specify --input <file> or --stdin")
        return

    # Handle multiple queries (comma-separated)
    if "," in query_str:
        queries = query_str.split(",")
    else:
        queries = [query_str]

    run_queries(data, queries, compact, raw_output)

main()
