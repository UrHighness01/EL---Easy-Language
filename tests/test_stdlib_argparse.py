"""Tests for EL argparse stdlib wrapper."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str):
    lexer = Lexer(code)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp = Interpreter()
    interp.exec(ast)
    return interp.env.values


def test_basic_optional(tmp_path):
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test program")
argparse.add_argument(parser, "--name", type="str", default="world", help="Your name")
args = argparse.parse_args(parser, [])
name = argparse.get(args, "name")
""")
    assert env["name"] == "world"


def test_optional_override():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test program")
argparse.add_argument(parser, "--count", type="int", default=1)
args = argparse.parse_args(parser, ["--count", "5"])
count = argparse.get(args, "count")
""")
    assert env["count"] == 5


def test_flag_absent():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_flag(parser, "--verbose", help="Enable verbose")
args = argparse.parse_args(parser, [])
v = argparse.get(args, "verbose")
""")
    assert env["v"] is False


def test_flag_present():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_flag(parser, "--verbose")
args = argparse.parse_args(parser, ["--verbose"])
v = argparse.get(args, "verbose")
""")
    assert env["v"] is True


def test_positional():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "filename", positional=true)
args = argparse.parse_args(parser, ["myfile.txt"])
fn = argparse.get(args, "filename")
""")
    assert env["fn"] == "myfile.txt"


def test_float_type():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--ratio", type="float", default=0.5)
args = argparse.parse_args(parser, ["--ratio", "0.75"])
r = argparse.get(args, "ratio")
""")
    assert abs(env["r"] - 0.75) < 0.001


def test_get_default():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--mode", default="fast")
args = argparse.parse_args(parser, [])
m = argparse.get(args, "mode", "slow")
""")
    assert env["m"] == "fast"


def test_multiple_args():
    env = run("""
import argparse
parser = argparse.ArgumentParser("test", "A test")
argparse.add_argument(parser, "--host", default="localhost")
argparse.add_argument(parser, "--port", type="int", default=8080)
args = argparse.parse_args(parser, ["--host", "example.com", "--port", "9090"])
host = argparse.get(args, "host")
port = argparse.get(args, "port")
""")
    assert env["host"] == "example.com"
    assert env["port"] == 9090
