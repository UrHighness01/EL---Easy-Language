"""Tests for pure EL humanize module (pure_stdlib/humanize.el)."""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    lexer = Lexer(code); tokens = lexer.lex()
    parser = Parser(tokens); ast = parser.parse()
    interp = Interpreter(); interp.exec(ast)
    return interp.env.values


def test_intcomma(monkeypatch):
    env = run("import humanize\nv = humanize.intcomma(1234567)", monkeypatch)
    assert env["v"] == "1,234,567"


def test_intcomma_small(monkeypatch):
    env = run("import humanize\nv = humanize.intcomma(123)", monkeypatch)
    assert env["v"] == "123"


def test_intcomma_neg(monkeypatch):
    env = run("import humanize\nv = humanize.intcomma(-1234)", monkeypatch)
    assert env["v"] == "-1,234"


def test_filesize_bytes(monkeypatch):
    env = run("import humanize\nv = humanize.filesize(500)", monkeypatch)
    assert "500" in env["v"]
    assert "B" in env["v"]


def test_filesize_kb(monkeypatch):
    env = run("import humanize\nv = humanize.filesize(2048)", monkeypatch)
    assert "KB" in env["v"]


def test_filesize_mb(monkeypatch):
    env = run("import humanize\nv = humanize.filesize(1048576)", monkeypatch)
    assert "MB" in env["v"]


def test_filesize_rounds_up_to_next_unit_kb_to_mb(monkeypatch):
    # 1048575 bytes is just under 1 MB; naive rounding of the KB value
    # (1023.999...) rounds to 1024.00 KB instead of bumping to the next unit.
    env = run("import humanize\nv = humanize.filesize(1048575)", monkeypatch)
    assert env["v"] == "1.00 MB"


def test_filesize_rounds_up_to_next_unit_mb_to_gb(monkeypatch):
    env = run("import humanize\nv = humanize.filesize(1073741823)", monkeypatch)
    assert env["v"] == "1.00 GB"


def test_ordinal_1st(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(1)", monkeypatch)
    assert env["v"] == "1st"


def test_ordinal_2nd(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(2)", monkeypatch)
    assert env["v"] == "2nd"


def test_ordinal_3rd(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(3)", monkeypatch)
    assert env["v"] == "3rd"


def test_ordinal_4th(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(4)", monkeypatch)
    assert env["v"] == "4th"


def test_ordinal_11th(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(11)", monkeypatch)
    assert env["v"] == "11th"


def test_ordinal_12th(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(12)", monkeypatch)
    assert env["v"] == "12th"


def test_ordinal_13th(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(13)", monkeypatch)
    assert env["v"] == "13th"


def test_ordinal_101st(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(101)", monkeypatch)
    assert env["v"] == "101st"


def test_ordinal_negative_1st(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(-1)", monkeypatch)
    assert env["v"] == "-1st"


def test_ordinal_negative_2nd(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(-2)", monkeypatch)
    assert env["v"] == "-2nd"


def test_ordinal_negative_11th(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(-11)", monkeypatch)
    assert env["v"] == "-11th"


def test_ordinal_negative_21st(monkeypatch):
    env = run("import humanize\nv = humanize.ordinal(-21)", monkeypatch)
    assert env["v"] == "-21st"


def test_pluralize(monkeypatch):
    env = run("import humanize\nv = humanize.pluralize(1, \"item\")\nv2 = humanize.pluralize(3, \"item\")", monkeypatch)
    assert env["v"] == "1 item"
    assert env["v2"] == "3 items"


def test_metric(monkeypatch):
    env = run("import humanize\nv = humanize.metric(1500)", monkeypatch)
    assert "K" in env["v"]


def test_metric_millions(monkeypatch):
    env = run("import humanize\nv = humanize.metric(2500000)", monkeypatch)
    assert "M" in env["v"]


def test_metric_negative_thousands(monkeypatch):
    # magnitude-based branching used the signed value, so a negative number
    # always fell into the <1000 branch regardless of actual magnitude
    env = run("import humanize\nv = humanize.metric(-1500)", monkeypatch)
    assert env["v"] == "-1.5K"


def test_metric_negative_millions(monkeypatch):
    env = run("import humanize\nv = humanize.metric(-2500000)", monkeypatch)
    assert env["v"] == "-2.5M"


def test_naturalday_today(monkeypatch):
    env = run("import humanize\nv = humanize.naturalday(0)", monkeypatch)
    assert env["v"] == "today"


def test_naturalday_yesterday(monkeypatch):
    env = run("import humanize\nv = humanize.naturalday(-1)", monkeypatch)
    assert env["v"] == "yesterday"


def test_naturaltime_just_now(monkeypatch):
    env = run("import humanize\nv = humanize.naturaltime(30)", monkeypatch)
    assert env["v"] == "just now"
