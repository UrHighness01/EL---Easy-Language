"""Tests for template, progress modules"""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_template_render(monkeypatch):
    env = run("import template\nr = template.render(\"Hello {{name}}!\", {\"name\": \"World\"})", monkeypatch)
    assert env["r"] == "Hello World!"

def test_template_render_missing(monkeypatch):
    env = run("import template\nr = template.render(\"{{a}} {{b}}\", {\"a\": \"x\"})", monkeypatch)
    assert "x" in env["r"]

def test_template_compile_render(monkeypatch):
    env = run("""import template
parts = template.compile("Hello {{name}}!")
r = template.render_compiled(parts, {"name": "EL"})
""", monkeypatch)
    assert env["r"] == "Hello EL!"

def test_template_compile_render_missing_key(monkeypatch):
    # render() falls back to leaving "{{key}}" untouched for missing keys;
    # render_compiled() silently dropped the placeholder instead, so the
    # compiled path's output diverged from the direct render() path.
    env = run("""import template
parts = template.compile("Hello {{name}}, {{missing}}!")
r = template.render_compiled(parts, {"name": "EL"})
""", monkeypatch)
    assert env["r"] == "Hello EL, {{missing}}!"

def test_progress_bar(monkeypatch):
    env = run("import progress\nr = progress.bar(50, 100, 10)", monkeypatch)
    assert "50%" in env["r"] and "[" in env["r"]

def test_progress_bytes_bar(monkeypatch):
    env = run("import progress\nr = progress.bytes_bar(500, 2048, 10)", monkeypatch)
    assert "B" in env["r"] or "KB" in env["r"]

def test_spinner_frames(monkeypatch):
    env = run("import progress\nf = progress.spinner_frames()\nc = len(f)", monkeypatch)
    assert env["c"] == 4

def test_dots(monkeypatch):
    env = run("import progress\nr = progress.dots(3, 3)", monkeypatch)
    assert env["r"] == "..."

def test_counter(monkeypatch):
    env = run("import progress\nr = progress.counter(5, 100, \"items: \")", monkeypatch)
    assert "5" in env["r"] and "100" in env["r"]

def test_eta(monkeypatch):
    env = run("import progress\nr = progress.eta(30, 50, 100)", monkeypatch)
    assert ":" in env["r"] or "--" in env["r"]

def test_eta_hours_scale(monkeypatch):
    # eta() for remaining >= 3600s (hour-scale) used an undefined 's' in the
    # h:m:s branch instead of computing seconds from remaining, raising an
    # undefined-variable error instead of returning a value.
    env = run("import progress\nr = progress.eta(7200, 1, 2)", monkeypatch)
    assert env["r"] == "2:00:00"
