# data_pipeline.el — A CSV data pipeline written entirely in EL
# Demonstrates: csv, json, pure_statistics, pure_algorithms, argparse, os, sys
#
# Pipeline stages: load -> filter -> transform -> aggregate -> output
# Usage:
#   el data_pipeline.el --input data.csv --filter "age>18" --group-by city --agg sum:salary
#   el data_pipeline.el --input data.csv --sort age --limit 10 --format json

import argparse
import json
import os
import sys

# ---------------------------------------------------------------------------
# CSV parser (manual, to avoid import complications in example)
# ---------------------------------------------------------------------------

def parse_csv_line(line, delimiter):
    fields = []
    current = ""
    in_quotes = false
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "\"" and not in_quotes:
            in_quotes = true
        elif ch == "\"" and in_quotes:
            in_quotes = false
        elif ch == delimiter and not in_quotes:
            fields = fields + [current]
            current = ""
        else:
            current = current + ch
        i = i + 1
    fields = fields + [current]
    return fields

def parse_csv(text, delimiter):
    lines = text.split("\n")
    if len(lines) == 0:
        return []
    headers = parse_csv_line(lines[0], delimiter)
    rows = []
    i = 1
    while i < len(lines):
        line = lines[i]
        if len(line.strip()) > 0:
            values = parse_csv_line(line, delimiter)
            row = {}
            j = 0
            while j < len(headers):
                if j < len(values):
                    row[headers[j]] = values[j]
                else:
                    row[headers[j]] = ""
                j = j + 1
            rows = rows + [row]
        i = i + 1
    return rows

def write_csv(rows, delimiter):
    if len(rows) == 0:
        return ""
    headers = []
    for k in rows[0]:
        headers = headers + [k]
    lines = [headers.join(delimiter)]
    for row in rows:
        values = []
        for h in headers:
            v = str(row.get(h, ""))
            if delimiter in v or "\"" in v:
                v = "\"" + v.replace("\"", "\"\"") + "\""
            values = values + [v]
        lines = lines + [values.join(delimiter)]
    return lines.join("\n")

# ---------------------------------------------------------------------------
# Type coercion
# ---------------------------------------------------------------------------

def coerce_value(v):
    # Try int
    try:
        return int(v)
    except:
        pass
    # Try float
    try:
        return float(v)
    except:
        pass
    # Boolean
    if v == "true" or v == "True" or v == "TRUE":
        return true
    if v == "false" or v == "False" or v == "FALSE":
        return false
    # Null
    if v == "" or v == "null" or v == "NULL" or v == "None":
        return null
    return v

def coerce_row(row):
    new_row = {}
    for k in row:
        new_row[k] = coerce_value(row[k])
    return new_row

# ---------------------------------------------------------------------------
# Filter engine — simple expression parser
# Supports: field>val, field<val, field==val, field!=val, field>=val, field<=val
# ---------------------------------------------------------------------------

def parse_filter(expr):
    ops = [">=", "<=", "!=", "==", ">", "<"]
    for op in ops:
        idx = expr.find(op)
        if idx >= 0:
            field = expr[0:idx].strip()
            value = expr[idx+len(op):].strip()
            return {"field": field, "op": op, "value": coerce_value(value)}
    return null

def apply_filter(row, f):
    if f == null:
        return true
    field = f["field"]
    op = f["op"]
    target = f["value"]
    if field not in row:
        return false
    actual = row[field]
    if op == "==":
        return actual == target
    if op == "!=":
        return actual != target
    if op == ">":
        return actual > target
    if op == "<":
        return actual < target
    if op == ">=":
        return actual >= target
    if op == "<=":
        return actual <= target
    return true

def filter_rows(rows, filter_expr):
    if filter_expr == null or filter_expr == "":
        return rows
    f = parse_filter(filter_expr)
    result = []
    for row in rows:
        if apply_filter(row, f):
            result = result + [row]
    return result

# ---------------------------------------------------------------------------
# Sort
# ---------------------------------------------------------------------------

def sort_rows(rows, sort_key, descending):
    # Simple insertion sort by key
    result = list(rows)
    n = len(result)
    i = 1
    while i < n:
        key_item = result[i]
        key_val = key_item.get(sort_key, null)
        j = i - 1
        while j >= 0:
            other_val = result[j].get(sort_key, null)
            should_swap = false
            if descending:
                if key_val != null and (other_val == null or key_val > other_val):
                    should_swap = true
            else:
                if key_val != null and (other_val == null or key_val < other_val):
                    should_swap = true
            if should_swap:
                result[j + 1] = result[j]
                j = j - 1
            else:
                break
        result[j + 1] = key_item
        i = i + 1
    return result

# ---------------------------------------------------------------------------
# Aggregation
# ---------------------------------------------------------------------------

def group_by(rows, key):
    groups = {}
    for row in rows:
        group_key = str(row.get(key, ""))
        if group_key not in groups:
            groups[group_key] = []
        groups[group_key] = groups[group_key] + [row]
    return groups

def agg_sum(rows, field):
    total = 0
    for row in rows:
        v = row.get(field, 0)
        if v != null:
            total = total + v
    return total

def agg_mean(rows, field):
    total = agg_sum(rows, field)
    if len(rows) == 0:
        return 0
    return total / len(rows)

def agg_count(rows, field):
    return len(rows)

def agg_min(rows, field):
    mn = null
    for row in rows:
        v = row.get(field, null)
        if v != null and (mn == null or v < mn):
            mn = v
    return mn

def agg_max(rows, field):
    mx = null
    for row in rows:
        v = row.get(field, null)
        if v != null and (mx == null or v > mx):
            mx = v
    return mx

def aggregate(groups, agg_spec):
    # agg_spec: "sum:field" or "mean:field" or "count" or "min:field" or "max:field"
    parts = agg_spec.split(":")
    fn_name = parts[0]
    field = null
    if len(parts) > 1:
        field = parts[1]

    results = []
    for group_key in groups:
        group_rows = groups[group_key]
        agg_val = null
        if fn_name == "sum":
            agg_val = agg_sum(group_rows, field)
        elif fn_name == "mean" or fn_name == "avg":
            agg_val = agg_mean(group_rows, field)
        elif fn_name == "count":
            agg_val = agg_count(group_rows, field)
        elif fn_name == "min":
            agg_val = agg_min(group_rows, field)
        elif fn_name == "max":
            agg_val = agg_max(group_rows, field)

        result_row = {"_group": group_key, "_count": len(group_rows)}
        if field != null:
            result_row[fn_name + "_" + field] = agg_val
        else:
            result_row[fn_name] = agg_val
        results = results + [result_row]

    return results

# ---------------------------------------------------------------------------
# Transform: select columns, rename, add computed columns
# ---------------------------------------------------------------------------

def select_columns(rows, columns):
    if columns == null or len(columns) == 0:
        return rows
    result = []
    for row in rows:
        new_row = {}
        for col in columns:
            new_row[col] = row.get(col, null)
        result = result + [new_row]
    return result

# ---------------------------------------------------------------------------
# Statistics summary
# ---------------------------------------------------------------------------

def numeric_summary(rows, field):
    values = []
    for row in rows:
        v = row.get(field, null)
        if v != null and type(v) != "str":
            values = values + [v]
    if len(values) == 0:
        return null
    total = agg_sum(rows, field)
    mean = total / len(values)
    mn = values[0]
    mx = values[0]
    for v in values:
        if v < mn:
            mn = v
        if v > mx:
            mx = v
    return {
        "count": len(values),
        "sum": total,
        "mean": mean,
        "min": mn,
        "max": mx
    }

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def output_table(rows, max_width):
    if len(rows) == 0:
        print("(empty)")
        return
    headers = []
    for k in rows[0]:
        headers = headers + [k]
    col_widths = {}
    for h in headers:
        col_widths[h] = len(h)
    for row in rows:
        for h in headers:
            v = str(row.get(h, ""))
            if len(v) > col_widths[h]:
                col_widths[h] = len(v)
            if col_widths[h] > max_width:
                col_widths[h] = max_width
    header_parts = []
    for h in headers:
        w = col_widths[h]
        padded = h
        while len(padded) < w:
            padded = padded + " "
        header_parts = header_parts + [padded]
    print(header_parts.join(" | "))
    sep_parts = []
    for h in headers:
        w = col_widths[h]
        sep = ""
        i = 0
        while i < w:
            sep = sep + "-"
            i = i + 1
        sep_parts = sep_parts + [sep]
    print(sep_parts.join("-+-"))
    for row in rows:
        parts = []
        for h in headers:
            v = str(row.get(h, ""))
            w = col_widths[h]
            if len(v) > w:
                v = v[0:w-1] + ">"
            while len(v) < w:
                v = v + " "
            parts = parts + [v]
        print(parts.join(" | "))

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("pipeline", "EL Data Pipeline")
    argparse.add_argument(parser, "--input", required=true, help="Input CSV file")
    argparse.add_argument(parser, "--delimiter", default=",", help="CSV delimiter")
    argparse.add_argument(parser, "--filter", help="Filter expression (e.g. age>18)")
    argparse.add_argument(parser, "--sort", help="Sort by column name")
    argparse.add_argument(parser, "--limit", type="int", default=0, help="Max rows to output")
    argparse.add_argument(parser, "--group-by", help="Group by column")
    argparse.add_argument(parser, "--agg", help="Aggregation (sum:col, mean:col, count)")
    argparse.add_argument(parser, "--select", help="Comma-separated columns to select")
    argparse.add_argument(parser, "--format", default="table", help="Output format: table, json, csv")
    argparse.add_argument(parser, "--summarize", help="Print numeric summary of a column")
    argparse.add_flag(parser, "--desc", help="Sort descending")
    argparse.add_flag(parser, "--coerce", help="Auto-convert numeric fields")

    args = argparse.parse_args(parser)
    input_file = argparse.get(args, "input")
    delimiter = argparse.get(args, "delimiter", ",")
    filter_expr = argparse.get(args, "filter")
    sort_key = argparse.get(args, "sort")
    limit = argparse.get(args, "limit", 0)
    group_key = argparse.get(args, "group_by")
    agg_spec = argparse.get(args, "agg")
    select_cols_str = argparse.get(args, "select")
    fmt = argparse.get(args, "format", "table")
    summarize_col = argparse.get(args, "summarize")
    descending = argparse.get(args, "desc", false)
    do_coerce = argparse.get(args, "coerce", false)

    # Load
    if not os.path_exists(input_file):
        print("Error: file not found: " + input_file)
        return

    text = open(input_file).read()
    rows = parse_csv(text, delimiter)
    print("Loaded " + str(len(rows)) + " rows.")

    # Coerce
    if do_coerce:
        coerced = []
        for row in rows:
            coerced = coerced + [coerce_row(row)]
        rows = coerced

    # Filter
    if filter_expr != null:
        rows = filter_rows(rows, filter_expr)
        print("After filter: " + str(len(rows)) + " rows.")

    # Select columns
    if select_cols_str != null:
        cols = select_cols_str.split(",")
        trimmed = []
        for c in cols:
            trimmed = trimmed + [c.strip()]
        rows = select_columns(rows, trimmed)

    # Numeric summary
    if summarize_col != null:
        summary = numeric_summary(rows, summarize_col)
        if summary == null:
            print("No numeric data found in column: " + summarize_col)
        else:
            print("Summary of '" + summarize_col + "':")
            for k in summary:
                print("  " + k + ": " + str(summary[k]))
        return

    # Group + aggregate
    if group_key != null:
        groups = group_by(rows, group_key)
        if agg_spec != null:
            rows = aggregate(groups, agg_spec)
        else:
            # Just show group counts
            count_rows = []
            for g in groups:
                count_rows = count_rows + [{"_group": g, "_count": len(groups[g])}]
            rows = count_rows

    # Sort
    if sort_key != null:
        rows = sort_rows(rows, sort_key, descending)

    # Limit
    if limit > 0 and len(rows) > limit:
        rows = rows[0:limit]

    # Output
    if fmt == "json":
        print(json.dumps(rows, indent=2))
    elif fmt == "csv":
        print(write_csv(rows, delimiter))
    else:
        output_table(rows, 30)

main()
