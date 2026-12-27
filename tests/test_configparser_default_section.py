"""Regression tests: configparser.ConfigParser's [DEFAULT] section wasn't
used as a fallback for other sections' get()/has_option()/options() at
all, and sections() leaked DEFAULT into its result (real Python's
ConfigParser excludes it). Also covers defaults()/items()/
remove_section()/remove_option(), which were missing entirely.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_default_section_fallback_in_get(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[DEFAULT]\\nhost = localhost\\n[server]\\nport = 8080\\n[other]\\nhost = remote\\n")
h_server = cfg.get("server", "host")
h_other = cfg.get("other", "host")
""", monkeypatch)
    assert env["h_server"] == "localhost"
    assert env["h_other"] == "remote"


def test_default_section_fallback_in_has_option_and_options(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[DEFAULT]\\nhost = localhost\\n[server]\\nport = 8080\\n")
has_host = cfg.has_option("server", "host")
opts = cfg.options("server")
""", monkeypatch)
    assert env["has_host"] is True
    assert sorted(env["opts"]) == ["host", "port"]


def test_sections_excludes_default(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[DEFAULT]\\nhost = localhost\\n[server]\\nport = 8080\\n")
secs = cfg.sections()
""", monkeypatch)
    assert env["secs"] == ["server"]


def test_defaults_and_items(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[DEFAULT]\\nhost = localhost\\n[server]\\nport = 8080\\n")
defs = cfg.defaults()
items = cfg.items("server")
""", monkeypatch)
    assert env["defs"] == {"host": "localhost"}
    assert ("host", "localhost") in env["items"]
    assert ("port", "8080") in env["items"]


def test_items_with_no_section_returns_all_sections(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[DEFAULT]\\nhost = localhost\\n[server]\\nport = 8080\\n[other]\\nhost = remote\\n")
all_items = cfg.items()
""", monkeypatch)
    result = dict(env["all_items"])
    assert set(result.keys()) == {"DEFAULT", "server", "other"}
    assert result["DEFAULT"] == {"host": "localhost"}
    assert result["server"] == {"host": "localhost", "port": "8080"}
    assert result["other"] == {"host": "remote"}


def test_remove_section_and_remove_option(monkeypatch):
    env = run("""
import configparser
cfg = configparser.ConfigParser()
cfg.read_string("[s1]\\nk = v\\n[s2]\\nk2 = v2\\n")
removed_opt = cfg.remove_option("s1", "k")
has_after_remove_opt = cfg.has_option("s1", "k")
removed_section = cfg.remove_section("s2")
secs_after = cfg.sections()
removed_missing = cfg.remove_section("nope")
""", monkeypatch)
    assert env["removed_opt"] is True
    assert env["has_after_remove_opt"] is False
    assert env["removed_section"] is True
    assert env["secs_after"] == ["s1"]
    assert env["removed_missing"] is False
