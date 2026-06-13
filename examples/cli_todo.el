# cli_todo.el — A command-line TODO list manager written in EL
# Demonstrates: argparse, json, os, sys, pathlib, file I/O
#
# Usage:
#   el cli_todo.el add "Buy groceries"
#   el cli_todo.el list
#   el cli_todo.el done 1
#   el cli_todo.el remove 1
#   el cli_todo.el clear

import argparse
import json
import os
import sys
import pathlib

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def get_db_path():
    home = os.getenv("HOME", ".")
    return home + "/.el_todo.json"

def load_todos():
    path = get_db_path()
    if not os.path_exists(path):
        return []
    text = pathlib.read_text(path)
    if text == "" or text == null:
        return []
    return json.loads(text)

def save_todos(todos):
    path = get_db_path()
    text = json.dumps(todos, indent=2)
    pathlib.write_text(path, text)

def next_id(todos):
    if len(todos) == 0:
        return 1
    max_id = 0
    for t in todos:
        if t["id"] > max_id:
            max_id = t["id"]
    return max_id + 1

# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_add(text):
    todos = load_todos()
    todo = {
        "id": next_id(todos),
        "text": text,
        "done": false
    }
    todos = todos + [todo]
    save_todos(todos)
    print("Added #" + str(todo["id"]) + ": " + text)

def cmd_list(show_all):
    todos = load_todos()
    if len(todos) == 0:
        print("No todos yet. Add one with: todo add <text>")
        return
    count = 0
    for t in todos:
        if show_all or not t["done"]:
            status = "[x]"
            if not t["done"]:
                status = "[ ]"
            print(status + " #" + str(t["id"]) + " " + t["text"])
            count = count + 1
    if count == 0:
        print("No pending todos. Use --all to see completed items.")

def cmd_done(todo_id):
    todos = load_todos()
    found = false
    new_todos = []
    for t in todos:
        if t["id"] == todo_id:
            t["done"] = true
            found = true
            print("Marked #" + str(todo_id) + " as done: " + t["text"])
        new_todos = new_todos + [t]
    if not found:
        print("Error: todo #" + str(todo_id) + " not found")
        return
    save_todos(new_todos)

def cmd_undone(todo_id):
    todos = load_todos()
    found = false
    new_todos = []
    for t in todos:
        if t["id"] == todo_id:
            t["done"] = false
            found = true
            print("Marked #" + str(todo_id) + " as not done: " + t["text"])
        new_todos = new_todos + [t]
    if not found:
        print("Error: todo #" + str(todo_id) + " not found")
        return
    save_todos(new_todos)

def cmd_remove(todo_id):
    todos = load_todos()
    new_todos = []
    removed = false
    for t in todos:
        if t["id"] == todo_id:
            removed = true
            print("Removed #" + str(todo_id) + ": " + t["text"])
        else:
            new_todos = new_todos + [t]
    if not removed:
        print("Error: todo #" + str(todo_id) + " not found")
        return
    save_todos(new_todos)

def cmd_clear():
    save_todos([])
    print("All todos cleared.")

def cmd_stats():
    todos = load_todos()
    total = len(todos)
    done_count = 0
    for t in todos:
        if t["done"]:
            done_count = done_count + 1
    pending = total - done_count
    print("Total: " + str(total))
    print("Done:  " + str(done_count))
    print("Pending: " + str(pending))

def cmd_search(query):
    todos = load_todos()
    results = []
    query_lower = query.lower()
    for t in todos:
        if query_lower in t["text"].lower():
            results = results + [t]
    if len(results) == 0:
        print("No todos matching: " + query)
        return
    for t in results:
        status = "[x]"
        if not t["done"]:
            status = "[ ]"
        print(status + " #" + str(t["id"]) + " " + t["text"])

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser("todo", "EL command-line TODO manager")
    subs = argparse.add_subparsers(parser, dest="command")

    add_p = argparse.add_subparser(subs, "add", "Add a new todo")
    argparse.add_argument(add_p, "text", positional=true, help="Todo text")

    list_p = argparse.add_subparser(subs, "list", "List todos")
    argparse.add_flag(list_p, "--all", help="Show completed todos too")

    done_p = argparse.add_subparser(subs, "done", "Mark todo as done")
    argparse.add_argument(done_p, "id", positional=true, type="int", help="Todo ID")

    undone_p = argparse.add_subparser(subs, "undone", "Mark todo as not done")
    argparse.add_argument(undone_p, "id", positional=true, type="int", help="Todo ID")

    remove_p = argparse.add_subparser(subs, "remove", "Remove a todo")
    argparse.add_argument(remove_p, "id", positional=true, type="int", help="Todo ID")

    argparse.add_subparser(subs, "clear", "Remove all todos")
    argparse.add_subparser(subs, "stats", "Show statistics")

    search_p = argparse.add_subparser(subs, "search", "Search todos")
    argparse.add_argument(search_p, "query", positional=true, help="Search query")

    args = argparse.parse_args(parser)
    cmd = argparse.get(args, "command")

    if cmd == "add":
        cmd_add(argparse.get(args, "text"))
    elif cmd == "list":
        cmd_list(argparse.get(args, "all", false))
    elif cmd == "done":
        cmd_done(argparse.get(args, "id"))
    elif cmd == "undone":
        cmd_undone(argparse.get(args, "id"))
    elif cmd == "remove":
        cmd_remove(argparse.get(args, "id"))
    elif cmd == "clear":
        cmd_clear()
    elif cmd == "stats":
        cmd_stats()
    elif cmd == "search":
        cmd_search(argparse.get(args, "query"))
    else:
        argparse.print_help(parser)

main()
