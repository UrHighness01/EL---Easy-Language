"""Tests for port_scanner.el example program."""
from __future__ import annotations
from pathlib import Path
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_file(filepath: str, code: str, monkeypatch):
    """Load an EL file then run extra code in the same interpreter."""
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()

    source = Path(filepath).read_text(encoding="utf-8")
    lexer = Lexer(source)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp.exec(ast)

    lexer2 = Lexer(code)
    tokens2 = lexer2.lex()
    parser2 = Parser(tokens2)
    ast2 = parser2.parse()
    interp.exec(ast2)
    return interp.env.values


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"
SCANNER_PATH = str(EXAMPLES_DIR / "port_scanner.el")


# ── get_service_name ──────────────────────────────────────────────────────────

def test_known_port(monkeypatch):
    env = run_file(SCANNER_PATH, """
svc = get_service_name(80)
""", monkeypatch)
    assert env["svc"] == "HTTP"


def test_known_port_22(monkeypatch):
    env = run_file(SCANNER_PATH, """
svc = get_service_name(22)
""", monkeypatch)
    assert env["svc"] == "SSH"


def test_known_port_443(monkeypatch):
    env = run_file(SCANNER_PATH, """
svc = get_service_name(443)
""", monkeypatch)
    assert env["svc"] == "HTTPS"


def test_unknown_port(monkeypatch):
    env = run_file(SCANNER_PATH, """
svc = get_service_name(9999)
""", monkeypatch)
    assert env["svc"] == "unknown"


def test_known_port_3306(monkeypatch):
    env = run_file(SCANNER_PATH, """
svc = get_service_name(3306)
""", monkeypatch)
    assert env["svc"] == "MySQL"


# ── parse_ports ───────────────────────────────────────────────────────────────

def test_parse_ports_range(monkeypatch):
    env = run_file(SCANNER_PATH, """
ports = parse_ports("", 1, 5)
count = len(ports)
first = ports[0]
last = ports[4]
""", monkeypatch)
    assert env["count"] == 5
    assert env["first"] == 1
    assert env["last"] == 5


def test_parse_ports_string(monkeypatch):
    env = run_file(SCANNER_PATH, """
ports = parse_ports("22,80,443", 0, 0)
count = len(ports)
p1 = ports[0]
p2 = ports[1]
p3 = ports[2]
""", monkeypatch)
    assert env["count"] == 3
    assert env["p1"] == 22
    assert env["p2"] == 80
    assert env["p3"] == 443


def test_parse_ports_single(monkeypatch):
    env = run_file(SCANNER_PATH, """
ports = parse_ports("8080", 0, 0)
count = len(ports)
""", monkeypatch)
    assert env["count"] == 1
    assert env["ports"][0] == 8080


# ── format_table ──────────────────────────────────────────────────────────────

def test_format_table_empty(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = []
t = format_table(results)
""", monkeypatch)
    t = env["t"]
    assert "PORT" in t
    assert "STATE" in t


def test_format_table_with_data(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = [{"port": 80, "state": "open", "service": "HTTP", "banner": "Apache/2.4"}]
t = format_table(results)
""", monkeypatch)
    t = env["t"]
    assert "80" in t
    assert "open" in t
    assert "HTTP" in t


def test_format_table_multiple(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = [{"port": 22, "state": "open", "service": "SSH", "banner": "OpenSSH"}, {"port": 80, "state": "open", "service": "HTTP", "banner": ""}]
t = format_table(results)
""", monkeypatch)
    t = env["t"]
    assert "22" in t
    assert "80" in t
    assert "SSH" in t
    assert "HTTP" in t


# ── format_json ───────────────────────────────────────────────────────────────

def test_format_json_empty(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = []
j = format_json(results)
""", monkeypatch)
    assert env["j"] == "[]"


def test_format_json_single(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = [{"port": 80, "state": "open", "service": "HTTP", "banner": ""}]
j = format_json(results)
""", monkeypatch)
    j = env["j"]
    assert "80" in j
    assert "open" in j
    assert "HTTP" in j


def test_format_json_multiple(monkeypatch):
    env = run_file(SCANNER_PATH, """
results = [{"port": 22, "state": "open", "service": "SSH", "banner": ""}, {"port": 80, "state": "filtered", "service": "HTTP", "banner": ""}]
j = format_json(results)
""", monkeypatch)
    j = env["j"]
    assert "22" in j
    assert "80" in j
    assert "filtered" in j
