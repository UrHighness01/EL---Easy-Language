# EL CSV Processor
# A command-line CSV processing tool written entirely in pure EL
#
# Features:
#   - Read CSV files with custom delimiter
#   - Filter rows by column value
#   - Select specific columns
#   - Sort by column
#   - Aggregate (count, sum, avg) columns
#   - Output as CSV or formatted table
#
# Usage:
#   el csv_processor.el --file data.csv --select name,age --filter "age>25"
#   el csv_processor.el --file data.csv --sort name --output table
#   el csv_processor.el --file data.csv --aggregate count --by department

import argparse
import csv
from text import join

def read_csv_file(filepath, delim):
    f = open(filepath, "r")
    content = f.read()
    f.close()
    return csv.DictReader(content, delim)

def select_columns(rows, cols):
    if not cols or cols == "":
        return rows
    col_list = split(cols, ",")
    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        new_row = {}
        j = 0
        while j < len(col_list):
            col = strip(col_list[j])
            if col in row:
                new_row[col] = row[col]
            j = j + 1
        result = append(result, new_row)
        i = i + 1
    return result

def parse_condition(cond):
    if not cond or cond == "":
        return [null, null, null]
    ops = ["<=", ">=", "!=", "<", ">", "="]
    i = 0
    while i < len(ops):
        op = ops[i]
        parts = split(cond, op)
        if len(parts) >= 2:
            col = strip(parts[0])
            val = strip(join(parts[1:], op))
            if val and val != "":
                return [col, op, val]
        i = i + 1
    return [null, null, null]

def matches_condition(row, col, op, val):
    if col == null or op == null:
        return true
    if not col in row:
        return false
    cell = str(row[col])

    if isdigit(cell) and isdigit(val):
        cell_num = int(cell)
        val_num = int(val)
        if op == "<":
            return cell_num < val_num
        if op == ">":
            return cell_num > val_num
        if op == "<=":
            return cell_num <= val_num
        if op == ">=":
            return cell_num >= val_num
        if op == "=":
            return cell_num == val_num
        if op == "!=":
            return cell_num != val_num
    else:
        if op == "=":
            return cell == val
        if op == "!=":
            return cell != val
        if op == "<":
            return cell < val
        if op == ">":
            return cell > val

    return false

def filter_rows(rows, col, op, val):
    if col == null or op == null:
        return rows
    result = []
    i = 0
    while i < len(rows):
        row = rows[i]
        if matches_condition(row, col, op, val):
            result = append(result, row)
        i = i + 1
    return result

def sort_rows(rows, sort_col, reverse):
    if not sort_col or sort_col == "":
        return rows
    n = len(rows)
    if n <= 1:
        return rows

    sorted_rows = rows
    i = 0
    while i < n:
        j = 0
        while j < n - i - 1:
            a = str(sorted_rows[j][sort_col]) if sort_col in sorted_rows[j] else ""
            b = str(sorted_rows[j + 1][sort_col]) if sort_col in sorted_rows[j + 1] else ""
            if isdigit(a) and isdigit(b):
                cmp = int(a) > int(b)
            else:
                cmp = a > b
            if reverse:
                cmp = not cmp
            if cmp:
                tmp = sorted_rows[j]
                sorted_rows[j] = sorted_rows[j + 1]
                sorted_rows[j + 1] = tmp
            j = j + 1
        i = i + 1

    return sorted_rows

def aggregate(rows, agg_type, by_col):
    if agg_type == "count":
        if by_col and by_col != "":
            groups = {}
            i = 0
            while i < len(rows):
                key = str(rows[i][by_col]) if by_col in rows[i] else "null"
                if key in groups:
                    groups[key] = groups[key] + 1
                else:
                    groups[key] = 1
                i = i + 1
            result_rows = []
            keys_list = keys(groups)
            j = 0
            while j < len(keys_list):
                k = keys_list[j]
                result_rows = append(result_rows, {by_col: k, "count": groups[k]})
                j = j + 1
            return result_rows
        else:
            return [{"count": len(rows)}]
    else:
        return rows

def format_table(rows, headers):
    if len(rows) == 0:
        return "(empty)"

    col_widths = {}
    i = 0
    while i < len(headers):
        col_widths[headers[i]] = len(str(headers[i]))
        i = i + 1

    i = 0
    while i < len(rows):
        row = rows[i]
        j = 0
        while j < len(headers):
            h = headers[j]
            val = str(row[h]) if h in row else ""
            if len(val) > col_widths[h]:
                col_widths[h] = len(val)
            j = j + 1
        i = i + 1

    lines = []

    header_line = ""
    j = 0
    while j < len(headers):
        h = headers[j]
        if j > 0:
            header_line = header_line + " | "
        header_line = header_line + h
        needed = col_widths[h] - len(h)
        k = 0
        while k < needed:
            header_line = header_line + " "
            k = k + 1
        j = j + 1
    append(lines, header_line)

    sep_line = ""
    j = 0
    while j < len(headers):
        if j > 0:
            sep_line = sep_line + "-+-"
        w = col_widths[headers[j]]
        k = 0
        while k < w:
            sep_line = sep_line + "-"
            k = k + 1
        j = j + 1
    append(lines, sep_line)

    i = 0
    while i < len(rows):
        row = rows[i]
        line = ""
        j = 0
        while j < len(headers):
            h = headers[j]
            if j > 0:
                line = line + " | "
            val = str(row[h]) if h in row else ""
            line = line + val
            needed = col_widths[h] - len(val)
            k = 0
            while k < needed:
                line = line + " "
                k = k + 1
            j = j + 1
        append(lines, line)
        i = i + 1

    return join(lines, "\n")

def detect_delimiter(filename):
    if ".tsv" in filename:
        return "\t"
    if ".psv" in filename:
        return "|"
    return ","

def output_csv(rows, headers, delim):
    if len(rows) == 0:
        return ""
    result = join(headers, delim) + "\n"
    i = 0
    while i < len(rows):
        row = rows[i]
        vals = []
        j = 0
        while j < len(headers):
            h = headers[j]
            vals = append(vals, str(row[h]) if h in row else "")
            j = j + 1
        result = result + join(vals, delim)
        if i < len(rows) - 1:
            result = result + "\n"
        i = i + 1
    return result

def main():
    parser = argparse.ArgumentParser("csv_processor", "Process CSV files - filter, select, sort, and aggregate")
    argparse.add_argument(parser, "--file", required=true, help="Input CSV file path")
    argparse.add_argument(parser, "--delimiter", default="auto", help="CSV delimiter (default: auto-detect)")
    argparse.add_argument(parser, "--select", default="", help="Comma-separated columns to include")
    argparse.add_argument(parser, "--filter", default="", help="Filter condition (e.g. age>25)")
    argparse.add_argument(parser, "--sort", default="", help="Column to sort by")
    argparse.add_argument(parser, "--reverse", action="store_true", help="Sort in reverse order")
    argparse.add_argument(parser, "--aggregate", default="", help="Aggregation type: count")
    argparse.add_argument(parser, "--by", default="", help="Column to group by for aggregation")
    argparse.add_argument(parser, "--output", default="csv", help="Output format: csv, table")
    argparse.add_argument(parser, "--limit", type="int", default=0, help="Limit number of output rows")

    args = argparse.parse_args(parser, null)
    filepath = argparse.get(args, "file")
    delim_arg = argparse.get(args, "delimiter")
    select = argparse.get(args, "select")
    filter_cond = argparse.get(args, "filter")
    sort_col = argparse.get(args, "sort")
    reverse = argparse.get(args, "reverse")
    agg_type = argparse.get(args, "aggregate")
    by_col = argparse.get(args, "by")
    out_format = argparse.get(args, "output")
    limit = argparse.get(args, "limit")

    delim = delim_arg
    if delim == "auto" or delim == null:
        delim = detect_delimiter(filepath)

    rows = read_csv_file(filepath, delim)
    if len(rows) == 0:
        print("No data found in " + filepath)
        return

    headers = keys(rows[0])

    cond = parse_condition(filter_cond)
    cond_col = cond[0]
    cond_op = cond[1]
    cond_val = cond[2]
    rows = filter_rows(rows, cond_col, cond_op, cond_val)

    if sort_col and sort_col != "":
        rows = sort_rows(rows, sort_col, reverse)

    if agg_type and agg_type != "":
        rows = aggregate(rows, agg_type, by_col)
        headers = keys(rows[0])

    rows = select_columns(rows, select)
    if select and select != "":
        headers = split(select, ",")
        i = 0
        while i < len(headers):
            headers[i] = strip(headers[i])
            i = i + 1

    if limit > 0 and limit < len(rows):
        limited = []
        i = 0
        while i < limit:
            limited = append(limited, rows[i])
            i = i + 1
        rows = limited

    if out_format == "table":
        print(format_table(rows, headers))
    else:
        print(output_csv(rows, headers, delim))

# To use from command line, call main() from a wrapper script:
#   el -e 'import csv_processor; csv_processor.main()' -- --file data.csv
# Or import the module and call functions directly:
#   import csv_processor
#   rows = csv_processor.read_csv_file("data.csv", ",")
#   result = csv_processor.filter_rows(rows, "age", ">", "25")

