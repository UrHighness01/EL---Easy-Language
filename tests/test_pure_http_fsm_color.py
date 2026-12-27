"""Tests for http_pure, fsm, color modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_http_status(monkeypatch):
    env = run("import http_pure\ns = http_pure.status_text(200)", monkeypatch)
    assert "OK" in env["s"]

def test_http_build_get(monkeypatch):
    env = run("import http_pure\nr = http_pure.build_request(\"GET\", \"/\", {\"H\": \"e\"})", monkeypatch)
    assert "GET" in env["r"]

def test_fsm_counter(monkeypatch):
    env = run("import fsm\nc = fsm.counter(5)\nv1 = c()\nv2 = c()", monkeypatch)
    assert env["v1"] == 5 and env["v2"] == 6

def test_fsm_cycle(monkeypatch):
    env = run("import fsm\nc = fsm.cycle([\"a\", \"b\"])\nv1 = c()\nv2 = c()", monkeypatch)
    assert env["v1"] == "a" and env["v2"] == "b"

def test_fsm_range_gen_advances_and_stops(monkeypatch):
    env = run(
        "import fsm\n"
        "g = fsm.range_gen(0, 3)\n"
        "v1 = g()\n"
        "v2 = g()\n"
        "v3 = g()\n"
        "v4 = g()\n",
        monkeypatch,
    )
    assert [env["v1"], env["v2"], env["v3"], env["v4"]] == [0, 1, 2, None]

def test_fsm_range_gen_negative_step(monkeypatch):
    env = run(
        "import fsm\n"
        "g = fsm.range_gen(3, 0, -1)\n"
        "v1 = g()\n"
        "v2 = g()\n"
        "v3 = g()\n"
        "v4 = g()\n",
        monkeypatch,
    )
    assert [env["v1"], env["v2"], env["v3"], env["v4"]] == [3, 2, 1, None]

def test_color_rgb_to_hex(monkeypatch):
    env = run("import color\nh = color.rgb_to_hex(255, 0, 0)", monkeypatch)
    assert env["h"] == "#ff0000"

def test_color_hex_to_rgb(monkeypatch):
    env = run("import color\nr = color.hex_to_rgb(\"#ff8800\")", monkeypatch)
    assert env["r"] == [255, 136, 0]

def test_color_hex_to_rgb_shorthand(monkeypatch):
    env = run("import color\nr = color.hex_to_rgb(\"#f80\")", monkeypatch)
    assert env["r"] == [255, 136, 0]

def test_color_named(monkeypatch):
    env = run("import color\nr = color.named_color(\"red\")", monkeypatch)
    assert env["r"] == [255, 0, 0]

def test_color_is_dark(monkeypatch):
    env = run("import color\nr = color.is_dark(0, 0, 0)", monkeypatch)
    assert env["r"] is True
