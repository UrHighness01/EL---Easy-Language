"""Tests for metrics module."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_metrics_create(monkeypatch):
    env = run("import metrics\nm = metrics.create()", monkeypatch)
    assert env["m"] is not None

def test_metrics_inc(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nmetrics.inc(m, \"req\", 3)\nv = metrics.counter(m, \"req\")", monkeypatch)
    assert env["v"] == 3

def test_metrics_inc_default(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nmetrics.inc(m, \"hits\")\nv = metrics.counter(m, \"hits\")", monkeypatch)
    assert env["v"] == 1

def test_metrics_gauge(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nmetrics.gauge_set(m, \"temp\", 36.5)\nv = metrics.gauge(m, \"temp\")", monkeypatch)
    assert abs(env["v"] - 36.5) < 0.001

def test_metrics_observe(monkeypatch):
    env = run("""import metrics
m = metrics.create()
metrics.observe(m, "latency", 10)
metrics.observe(m, "latency", 20)
metrics.observe(m, "latency", 30)
h = metrics.histogram(m, "latency")
cnt = h["count"]
total = h["sum"]
mn = h["min"]
mx = h["max"]
""", monkeypatch)
    assert env["cnt"] == 3 and env["total"] == 60 and env["mn"] == 10 and env["mx"] == 30

def test_metrics_counter_missing(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nv = metrics.counter(m, \"nonexistent\")", monkeypatch)
    assert env["v"] == 0

def test_metrics_reset(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nmetrics.inc(m, \"x\")\nmetrics.reset(m)\nv = metrics.counter(m, \"x\")", monkeypatch)
    assert env["v"] == 0

def test_metrics_counters_list(monkeypatch):
    env = run("import metrics\nm = metrics.create()\nmetrics.inc(m, \"a\")\nmetrics.inc(m, \"b\")\ncs = metrics.counters_list(m)\nka = \"a\" in cs\nkb = \"b\" in cs", monkeypatch)
    assert env["ka"] is True and env["kb"] is True
