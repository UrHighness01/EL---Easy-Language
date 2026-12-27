"""Tests for irc and perm modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_irc_privmsg(monkeypatch):
    env = run("import irc\nr = irc.privmsg(\"#test\", \"hello\")", monkeypatch)
    assert "PRIVMSG" in env["r"] and "#test" in env["r"] and "hello" in env["r"]

def test_irc_join(monkeypatch):
    env = run("import irc\nr = irc.join_channel(\"#chan\")", monkeypatch)
    assert "JOIN" in env["r"]

def test_irc_nick(monkeypatch):
    env = run("import irc\nr = irc.nick(\"mybot\")", monkeypatch)
    assert "NICK mybot" in env["r"]

def test_irc_pong(monkeypatch):
    env = run("import irc\nr = irc.pong(\"server.com\")", monkeypatch)
    assert "PONG" in env["r"]

def test_irc_parse(monkeypatch):
    env = run("""import irc
p = irc.parse_message(":nick!user@host PRIVMSG #chan :Hello there!")
cmd = p["command"]
prefix = p["prefix"]
trailing = p["trailing"]
""", monkeypatch)
    assert env["cmd"] == "PRIVMSG" and env["trailing"] == "Hello there!"

def test_irc_parse_leading_trailing(monkeypatch):
    # Trailing param immediately after the command, with no params in between.
    env = run("""import irc
p = irc.parse_message("PRIVMSG :hello world")
cmd = p["command"]
trailing = p["trailing"]
params = p["params"]
""", monkeypatch)
    assert env["cmd"] == "PRIVMSG"
    assert env["trailing"] == "hello world"
    assert env["params"] == []

def test_perm_create(monkeypatch):
    env = run("""import perm
p = perm.create("read", "write", "delete")
n = p.names()
c = len(n)
""", monkeypatch)
    assert env["c"] == 3

def test_perm_grant_check(monkeypatch):
    env = run("""import perm
p = perm.create("read", "write")
p.grant("read")
r1 = p.check("read")
r2 = p.check("write")
""", monkeypatch)
    assert env["r1"] is True and env["r2"] is False

def test_perm_revoke(monkeypatch):
    env = run("""import perm
p = perm.create("read", "write")
p.grant_all()
p.revoke("write")
r = p.check("write")
""", monkeypatch)
    assert env["r"] is False

def test_perm_list(monkeypatch):
    env = run("""import perm
p = perm.create("a", "b", "c")
p.grant("a")
p.grant("c")
l = p.list()
c = len(l)
""", monkeypatch)
    assert env["c"] == 2
