# grep_tool.el — A grep-like search tool written entirely in EL
# Demonstrates: regex, argparse, os, sys, subprocess, pathlib
#
# Usage:
#   el grep_tool.el --pattern "def " --files "*.py" --recursive
#   el grep_tool.el --pattern "TODO" --dir . --count-only
#   el grep_tool.el --pattern "[0-9]+" --files "data.txt" --line-numbers

import regex
import argparse
import os
import sys
import pathlib

# ---------------------------------------------------------------------------
# File reading with error handling
# ---------------------------------------------------------------------------

def read_file_lines(path):
    try:
        text = pathlib.read_text(path)
        if text == null:
            return []
        return text.split("\n")
    except:
        return null

def is_text_file(path):
    # Heuristic: skip binary files by checking extension
    binary_exts = [".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".tar",
                   ".gz", ".bz2", ".exe", ".bin", ".so", ".dylib", ".dll",
                   ".pyc", ".pyo", ".class", ".o", ".a"]
    for ext in binary_exts:
        if path.endswith(ext):
            return false
    return true

# ---------------------------------------------------------------------------
# File discovery
# ---------------------------------------------------------------------------

def find_files_in_dir(dir_path, extensions, recursive):
    found = []
    entries = os.listdir(dir_path)
    for entry in entries:
        full = dir_path + "/" + entry
        if os.path_isdir(full):
            if recursive and not entry.startswith("."):
                sub = find_files_in_dir(full, extensions, recursive)
                found = found + sub
        else:
            if len(extensions) == 0:
                if is_text_file(full):
                    found = found + [full]
            else:
                for ext in extensions:
                    if entry.endswith(ext):
                        found = found + [full]
                        break
    return found

def collect_files(files_arg, dir_arg, extensions, recursive):
    all_files = []
    if files_arg != null:
        for f in files_arg:
            if os.path_exists(f):
                all_files = all_files + [f]
            else:
                print("Warning: file not found: " + f)
    if dir_arg != null:
        found = find_files_in_dir(dir_arg, extensions, recursive)
        all_files = all_files + found
    return all_files

# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

def search_file(path, pattern, flags, case_insensitive, whole_word):
    search_flags = 0
    if case_insensitive:
        search_flags = 1  # assume IGNORECASE = 1

    if whole_word:
        pattern = "\\b" + pattern + "\\b"

    lines = read_file_lines(path)
    if lines == null:
        return null

    matches = []
    line_num = 1
    for line in lines:
        m = regex.search(pattern, line, search_flags)
        if m != null:
            matches = matches + [{
                "line_num": line_num,
                "line": line,
                "match_start": m["start"],
                "match_end": m["end"],
                "matched": m["matched_text"]
            }]
        line_num = line_num + 1
    return matches

# ---------------------------------------------------------------------------
# Output formatters
# ---------------------------------------------------------------------------

def format_match_normal(path, match, show_line_numbers, colorize):
    line_info = ""
    if show_line_numbers:
        line_info = str(match["line_num"]) + ":"
    return path + ":" + line_info + match["line"]

def format_match_only(match):
    return match["matched"]

def print_results(results, show_line_numbers, only_matching, count_only, files_with_matches, files_without_matches):
    total_matches = 0
    files_matched = []
    files_no_match = []

    for file_result in results:
        path = file_result["path"]
        matches = file_result["matches"]

        if matches == null:
            continue

        match_count = len(matches)
        total_matches = total_matches + match_count

        if match_count > 0:
            files_matched = files_matched + [path]
        else:
            files_no_match = files_no_match + [path]

        if files_with_matches or files_without_matches:
            continue

        if count_only:
            if match_count > 0:
                print(path + ":" + str(match_count))
            continue

        for match in matches:
            if only_matching:
                print(format_match_only(match))
            else:
                print(format_match_normal(path, match, show_line_numbers, false))

    if files_with_matches:
        for f in files_matched:
            print(f)

    if files_without_matches:
        for f in files_no_match:
            print(f)

    return total_matches

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("grep", "EL grep-like search tool")
    argparse.add_argument(parser, "--pattern", required=true, help="Regex pattern to search")
    argparse.add_argument(parser, "--files", nargs="+", help="Files to search")
    argparse.add_argument(parser, "--dir", help="Directory to search")
    argparse.add_argument(parser, "--ext", nargs="+", help="File extensions to include (e.g. .py .el)")
    argparse.add_flag(parser, "--recursive", help="Search directories recursively")
    argparse.add_flag(parser, "--ignore-case", help="Case-insensitive matching")
    argparse.add_flag(parser, "--line-numbers", help="Show line numbers")
    argparse.add_flag(parser, "--count", help="Print count of matches per file")
    argparse.add_flag(parser, "--only-matching", help="Print only the matched part")
    argparse.add_flag(parser, "--files-with-matches", help="Print only filenames with matches")
    argparse.add_flag(parser, "--files-without-match", help="Print filenames without matches")
    argparse.add_flag(parser, "--whole-word", help="Match whole words only")

    args = argparse.parse_args(parser)
    pattern = argparse.get(args, "pattern")
    files_arg = argparse.get(args, "files")
    dir_arg = argparse.get(args, "dir")
    extensions = argparse.get(args, "ext") or []
    recursive = argparse.get(args, "recursive", false)
    ignore_case = argparse.get(args, "ignore_case", false)
    show_line_numbers = argparse.get(args, "line_numbers", false)
    count_only = argparse.get(args, "count", false)
    only_matching = argparse.get(args, "only_matching", false)
    files_with = argparse.get(args, "files_with_matches", false)
    files_without = argparse.get(args, "files_without_match", false)
    whole_word = argparse.get(args, "whole_word", false)

    if files_arg == null and dir_arg == null:
        print("Error: specify --files or --dir")
        return

    all_files = collect_files(files_arg, dir_arg, extensions, recursive)
    if len(all_files) == 0:
        print("No files to search.")
        return

    results = []
    for path in all_files:
        matches = search_file(path, pattern, 0, ignore_case, whole_word)
        results = results + [{"path": path, "matches": matches}]

    total = print_results(results, show_line_numbers, only_matching, count_only, files_with, files_without)
    if not files_with and not files_without and not count_only:
        print("---")
        print("Total matches: " + str(total) + " in " + str(len(all_files)) + " files")

main()
