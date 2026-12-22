"""Tests for pure EL ansi module (pure_stdlib/ansi.el).

Expected sequences are the literal, documented ANSI/VT100 escape codes
(CSI/SGR per ECMA-48), not derived from the EL implementation, so these
catch divergence from the real terminal standard.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser

ESC = chr(27)


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_cursor_movement(monkeypatch):
    env = run("""import ansi
up = ansi.cursor_up(3)
down = ansi.cursor_down(2)
right = ansi.cursor_right(1)
left = ansi.cursor_left(5)
""", monkeypatch)
    assert env["up"] == f"{ESC}[3A"
    assert env["down"] == f"{ESC}[2B"
    assert env["right"] == f"{ESC}[1C"
    assert env["left"] == f"{ESC}[5D"


def test_cursor_movement_defaults_to_one(monkeypatch):
    env = run("""import ansi
up = ansi.cursor_up()
""", monkeypatch)
    assert env["up"] == f"{ESC}[1A"


def test_cursor_pos(monkeypatch):
    env = run("""import ansi
pos = ansi.cursor_pos(5, 10)
default_pos = ansi.cursor_pos()
""", monkeypatch)
    assert env["pos"] == f"{ESC}[5;10H"
    assert env["default_pos"] == f"{ESC}[1;1H"


def test_cursor_save_restore(monkeypatch):
    env = run("""import ansi
save = ansi.cursor_save()
restore = ansi.cursor_restore()
""", monkeypatch)
    assert env["save"] == f"{ESC}7"
    assert env["restore"] == f"{ESC}8"


def test_clear_sequences(monkeypatch):
    env = run("""import ansi
screen = ansi.clear_screen()
line = ansi.clear_line()
eol = ansi.clear_to_eol()
""", monkeypatch)
    assert env["screen"] == f"{ESC}[2J{ESC}[1;1H"
    assert env["line"] == f"{ESC}[2K"
    assert env["eol"] == f"{ESC}[K"


def test_cursor_visibility(monkeypatch):
    env = run("""import ansi
hide = ansi.hide_cursor()
show = ansi.show_cursor()
""", monkeypatch)
    assert env["hide"] == f"{ESC}[?25l"
    assert env["show"] == f"{ESC}[?25h"


def test_truecolor_fg_bg(monkeypatch):
    env = run("""import ansi
f = ansi.fg(255, 0, 128)
b = ansi.bg(10, 20, 30)
""", monkeypatch)
    assert env["f"] == f"{ESC}[38;2;255;0;128m"
    assert env["b"] == f"{ESC}[48;2;10;20;30m"


def test_sgr_text_attributes(monkeypatch):
    env = run("""import ansi
r = ansi.reset()
bo = ansi.bold()
di = ansi.dim()
it = ansi.italic()
un = ansi.underline()
bl = ansi.blink()
rv = ansi.reverse()
""", monkeypatch)
    assert env["r"] == f"{ESC}[0m"
    assert env["bo"] == f"{ESC}[1m"
    assert env["di"] == f"{ESC}[2m"
    assert env["it"] == f"{ESC}[3m"
    assert env["un"] == f"{ESC}[4m"
    assert env["bl"] == f"{ESC}[5m"
    assert env["rv"] == f"{ESC}[7m"


def test_256_color(monkeypatch):
    env = run("""import ansi
f = ansi.color256(196)
b = ansi.bg256(21)
""", monkeypatch)
    assert env["f"] == f"{ESC}[38;5;196m"
    assert env["b"] == f"{ESC}[48;5;21m"


def test_color_table_structure(monkeypatch):
    env = run("""import ansi
t = ansi.color_table()
""", monkeypatch)
    table = env["t"]
    # 256 color blocks, each with its 256-color escape, a block glyph, and a reset
    assert table.count("█") == 256
    assert table.count(f"{ESC}[0m") == 256
    # one newline every 16 entries (after indices 16,32,...,240) -> 15 newlines
    assert table.count("\n") == 15
