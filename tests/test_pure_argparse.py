"""Tests for pure EL argparse module (pure_stdlib/argparse.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


# ── Basic parser creation ─────────────────────────────────────────────────────

def test_create_parser(monkeypatch):
    env = run("""
import argparse
p = argparse.ArgumentParser("test", "A test program")
""", monkeypatch)
    assert env["p"] is not None
    assert isinstance(env["p"], dict)


# ── Optional arguments ────────────────────────────────────────────────────────

def test_optional_default(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test program")
argparse.add_argument(parser, "--name", type="str", default="world")
args = argparse.parse_args(parser, [])
name = argparse.get(args, "name")
""", monkeypatch)
    assert env["name"] == "world"


def test_optional_override(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test program")
argparse.add_argument(parser, "--count", type="int", default=1)
args = argparse.parse_args(parser, ["--count", "5"])
count = argparse.get(args, "count")
""", monkeypatch)
    assert env["count"] == 5


def test_optional_float(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--ratio", type="float", default=0.5)
args = argparse.parse_args(parser, ["--ratio", "0.75"])
r = argparse.get(args, "ratio")
""", monkeypatch)
    assert abs(env["r"] - 0.75) < 0.001


def test_optional_str(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--name", type="str", default="alice")
args = argparse.parse_args(parser, ["--name", "bob"])
name = argparse.get(args, "name")
""", monkeypatch)
    assert env["name"] == "bob"


# ── Boolean flags ─────────────────────────────────────────────────────────────

def test_flag_absent(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_flag(parser, "--verbose")
args = argparse.parse_args(parser, [])
v = argparse.get(args, "verbose")
""", monkeypatch)
    assert env["v"] is False


def test_flag_present(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_flag(parser, "--verbose")
args = argparse.parse_args(parser, ["--verbose"])
v = argparse.get(args, "verbose")
""", monkeypatch)
    assert env["v"] is True


# ── Positional arguments ──────────────────────────────────────────────────────

def test_positional(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "filename", positional=true)
args = argparse.parse_args(parser, ["myfile.txt"])
fn = argparse.get(args, "filename")
""", monkeypatch)
    assert env["fn"] == "myfile.txt"


def test_multiple_positionals(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "src", positional=true)
argparse.add_argument(parser, "dst", positional=true)
args = argparse.parse_args(parser, ["in.txt", "out.txt"])
src = argparse.get(args, "src")
dst = argparse.get(args, "dst")
""", monkeypatch)
    assert env["src"] == "in.txt"
    assert env["dst"] == "out.txt"


# ── Mixed arguments ───────────────────────────────────────────────────────────

def test_mixed_args(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--host", default="localhost")
argparse.add_argument(parser, "--port", type="int", default=8080)
argparse.add_argument(parser, "filename", positional=true)
args = argparse.parse_args(parser, ["--host", "example.com", "--port", "9090", "data.txt"])
host = argparse.get(args, "host")
port = argparse.get(args, "port")
fn = argparse.get(args, "filename")
""", monkeypatch)
    assert env["host"] == "example.com"
    assert env["port"] == 9090
    assert env["fn"] == "data.txt"


# ── get with default ──────────────────────────────────────────────────────────

def test_get_default(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--mode", default="fast")
args = argparse.parse_args(parser, [])
m = argparse.get(args, "mode", "slow")
""", monkeypatch)
    assert env["m"] == "fast"


def test_get_missing_key(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
args = argparse.parse_args(parser, [])
v = argparse.get(args, "nonexistent", "fallback")
""", monkeypatch)
    assert env["v"] == "fallback"


# ── parse_known_args ──────────────────────────────────────────────────────────

def test_parse_known_args(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--known", default="no")
result = argparse.parse_known_args(parser, ["--known", "yes", "--unknown", "x"])
parsed = result[0]
remaining = result[1]
known = argparse.get(parsed, "known")
""", monkeypatch)
    assert env["known"] == "yes"
    assert "x" in str(env["remaining"])


# ── Help / usage (smoke test - just ensure it doesn't crash) ──────────────────

def test_print_help(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--name", help="Your name")
argparse.add_flag(parser, "--verbose", help="Be verbose")
argparse.add_argument(parser, "file", positional=true, help="Input file")
h = argparse.print_help(parser)
""", monkeypatch)
    # print_help returns the help string
    assert "test" in str(env["h"])
    assert "Your name" in str(env["h"])


# ── Choices ───────────────────────────────────────────────────────────────────

def test_choices(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--color", choices=["red", "green", "blue"], default="red")
args1 = argparse.parse_args(parser, ["--color", "green"])
c1 = argparse.get(args1, "color")
""", monkeypatch)
    assert env["c1"] == "green"


def test_choices_invalid(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--color", choices=["red", "green", "blue"], default="red")
error = null
try:
    args = argparse.parse_args(parser, ["--color", "yellow"])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None


# ── Subparsers ────────────────────────────────────────────────────────────────

def test_subparsers(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("cli", "A CLI tool")
subs = argparse.add_subparsers(parser, "command")
run_cmd = argparse.add_subparser(subs, "run", "Run the task")
argparse.add_argument(run_cmd, "--verbose", action="store_true")
args = argparse.parse_args(parser, ["run", "--verbose"])
cmd = argparse.get(args, "command")
v = argparse.get(args, "verbose")
""", monkeypatch)
    assert env["cmd"] == "run"
    assert env["v"] is True


# ── nargs ─────────────────────────────────────────────────────────────────────

def test_nargs_plus(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "files", positional=true, nargs="+")
args = argparse.parse_args(parser, ["a.txt", "b.txt", "c.txt"])
files = argparse.get(args, "files")
count = len(files)
""", monkeypatch)
    assert env["count"] == 3
    assert env["files"] == ["a.txt", "b.txt", "c.txt"]


def test_nargs_star(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "files", positional=true, nargs="*")
args = argparse.parse_args(parser, [])
files = argparse.get(args, "files")
""", monkeypatch)
    assert env["files"] == []


# ── Required optional ─────────────────────────────────────────────────────────

def test_required_optional(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--name", required=true)
args = argparse.parse_args(parser, ["--name", "alice"])
name = argparse.get(args, "name")
""", monkeypatch)
    assert env["name"] == "alice"


def test_required_optional_missing_raises(monkeypatch):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--name", required=true)
error = null
try:
    args = argparse.parse_args(parser, [])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None
    assert "--name" in str(env["error"])
    assert "required" in str(env["error"])


# ── Optional missing its value ────────────────────────────────────────────────

def test_optional_missing_value_raises(monkeypatch):
    # "--count" at the very end of argv, with nothing after it, used to
    # silently leave the dest as null instead of raising - previously
    # `_parse_optionals` only checked `i + 1 < end` before consuming a
    # value, so a trailing flag with no value attached was accepted as
    # valid and produced no error at all.
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--count", type="int")
error = null
try:
    args = argparse.parse_args(parser, ["--count"])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None
    assert "--count" in str(env["error"])


def test_optional_followed_by_flag_raises(monkeypatch):
    # "--count" immediately followed by another flag (rather than a
    # value) should also be treated as missing its value, matching
    # Python's argparse, instead of swallowing the next flag's name as
    # the value.
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--count", type="int")
argparse.add_flag(parser, "--verbose")
error = null
try:
    args = argparse.parse_args(parser, ["--count", "--verbose"])
except e:
    error = e
""", monkeypatch)
    assert env["error"] is not None
    assert "--count" in str(env["error"])
