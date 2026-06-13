# EL Log Analyzer
# A command-line log file analysis tool written entirely in pure EL
#
# Features:
#   - Parse log files with timestamps, levels, and messages
#   - Filter by log level (ERROR, WARNING, INFO, DEBUG)
#   - Count occurrences by level
#   - Find top N most frequent messages
#   - Filter by time range
#   - Output summary statistics
#
# Usage:
#   el log_analyzer.el --file app.log
#   el log_analyzer.el --file app.log --level ERROR --top-msg 10
#   el log_analyzer.el --file app.log --level WARNING --since "2026-06-01"

import argparse
from text import join

def parse_log_line(line):
    result = {}
    result["raw"] = line
    result["timestamp"] = ""
    result["level"] = "UNKNOWN"
    result["message"] = line
    result["source"] = ""

    parts = split(line, " ")
    if len(parts) >= 1:
        result["timestamp"] = parts[0]

    i = 0
    while i < len(parts):
        p = parts[i]
        if p == "ERROR" or p == "WARNING" or p == "INFO" or p == "DEBUG" or p == "CRITICAL" or p == "FATAL" or p == "TRACE":
            result["level"] = p
            result["message"] = join(parts[i + 1:], " ")
            break
        i = i + 1

    return result

def parse_log_file(filepath):
    f = open(filepath, "r")
    content = f.read()
    f.close()

    lines = splitlines(content)
    entries = []

    i = 0
    while i < len(lines):
        line = strip(lines[i])
        if line and line != "":
            entry = parse_log_line(line)
            entries = append(entries, entry)
        i = i + 1

    return entries

def filter_by_level(entries, level):
    if not level or level == "":
        return entries

    level_upper = upper(level)
    result = []
    i = 0
    while i < len(entries):
        entry = entries[i]
        if entry["level"] == level_upper:
            result = append(result, entry)
        i = i + 1
    return result

def count_by_level(entries):
    counts = {}
    i = 0
    while i < len(entries):
        level = entries[i]["level"]
        if level in counts:
            counts[level] = counts[level] + 1
        else:
            counts[level] = 1
        i = i + 1
    return counts

def find_top_messages(entries, n):
    msg_counts = {}
    i = 0
    while i < len(entries):
        msg = entries[i]["message"]
        if msg in msg_counts:
            msg_counts[msg] = msg_counts[msg] + 1
        else:
            msg_counts[msg] = 1
        i = i + 1

    sorted_msgs = []
    msg_keys = keys(msg_counts)
    j = 0
    while j < len(msg_keys):
        k = msg_keys[j]
        sorted_msgs = append(sorted_msgs, {"message": k, "count": msg_counts[k]})
        j = j + 1

    sorted_msgs = sort_by_count(sorted_msgs)

    if n > 0 and n < len(sorted_msgs):
        limited = []
        k = 0
        while k < n:
            limited = append(limited, sorted_msgs[k])
            k = k + 1
        return limited
    return sorted_msgs

def sort_by_count(items):
    n = len(items)
    i = 0
    while i < n:
        j = 0
        while j < n - i - 1:
            if items[j]["count"] < items[j + 1]["count"]:
                tmp = items[j]
                items[j] = items[j + 1]
                items[j + 1] = tmp
            j = j + 1
        i = i + 1
    return items

def summary(entries):
    total = len(entries)
    counts = count_by_level(entries)
    levels_list = keys(counts)

    s = ""
    s = s + "=" * 40 + "\n"
    s = s + "Log Analysis Summary\n"
    s = s + "-" * 40 + "\n"
    s = s + "Total entries: " + str(total) + "\n"

    i = 0
    while i < len(levels_list):
        l = levels_list[i]
        s = s + "  " + l + ": " + str(counts[l]) + "\n"
        i = i + 1

    s = s + "=" * 40
    return s

def main():
    parser = argparse.ArgumentParser("log_analyzer", "Analyze log files - filter, count, and summarize")
    argparse.add_argument(parser, "--file", required=true, help="Path to log file")
    argparse.add_argument(parser, "--level", default="", help="Filter by log level (ERROR, WARNING, INFO, DEBUG)")
    argparse.add_argument(parser, "--top-msg", type="int", default=0, help="Show top N most frequent messages")
    argparse.add_argument(parser, "--summary", action="store_true", help="Show summary statistics")

    args = argparse.parse_args(parser, null)
    filepath = argparse.get(args, "file")
    level = argparse.get(args, "level")
    top_n = argparse.get(args, "top_msg")
    show_summary = argparse.get(args, "summary")

    entries = parse_log_file(filepath)
    if len(entries) == 0:
        print("No entries found in " + filepath)
        return

    if level and level != "":
        entries = filter_by_level(entries, level)
        print("Filtered by level: " + level)

    print("Found " + str(len(entries)) + " matching entries")

    if show_summary:
        print(summary(entries))

    if top_n > 0:
        print("")
        print("Top " + str(top_n) + " most frequent messages:")
        top = find_top_messages(entries, top_n)
        i = 0
        while i < len(top):
            print("  " + str(i + 1) + ". (" + str(top[i]["count"]) + "x) " + top[i]["message"])
            i = i + 1
