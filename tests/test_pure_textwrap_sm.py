"""Tests for textwrap and statemachine modules."""
from __future__ import annotations
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_wrap_short(monkeypatch):
    # textwrap.wrap() returns a list of lines (matching real Python),
    # not a single "\n"-joined string - that's textwrap.fill()'s job.
    env = run("import textwrap\nr = textwrap.wrap(\"hello\", 70)", monkeypatch)
    assert env["r"] == ["hello"]

def test_wrap_long(monkeypatch):
    env = run("import textwrap\nr = textwrap.wrap(\"hello world foo bar\", 10)", monkeypatch)
    assert len(env["r"]) > 1

def test_fill_short(monkeypatch):
    env = run("import textwrap\nr = textwrap.fill(\"hello\", 70)", monkeypatch)
    assert env["r"] == "hello"

def test_fill_long(monkeypatch):
    env = run("import textwrap\nr = textwrap.fill(\"hello world foo bar\", 10)", monkeypatch)
    assert "\n" in env["r"]

def test_shorten(monkeypatch):
    env = run("import textwrap\nr = textwrap.shorten(\"hello world\", 8)", monkeypatch)
    assert "..." in env["r"]

def test_shorten_fits(monkeypatch):
    env = run("import textwrap\nr = textwrap.shorten(\"hi\", 8)", monkeypatch)
    assert env["r"] == "hi"

def test_shorten_matches_python_exactly(monkeypatch):
    # Regression test: shorten() used the wrong placeholder ("..." instead
    # of Python's default " [...]") and cut mid-word by character count
    # instead of dropping whole trailing words.
    env = run(
        'import textwrap\nr = textwrap.shorten("This is a long sentence", 15)',
        monkeypatch,
    )
    assert env["r"] == "This is a [...]"

def test_shorten_collapses_whitespace(monkeypatch):
    env = run(
        'import textwrap\nr = textwrap.shorten("Hello   world  foo bar", 100)',
        monkeypatch,
    )
    assert env["r"] == "Hello world foo bar"

def test_dedent_preserves_trailing_newline(monkeypatch):
    # Regression test: dedent() split on splitlines()/joined with "\n",
    # which silently drops a trailing newline (splitlines() never
    # produces a trailing empty-string entry for one) - real Python's
    # dedent() always preserves the original line structure exactly.
    env = run(
        'import textwrap\nr = textwrap.dedent("    line1\\n    line2\\n")',
        monkeypatch,
    )
    assert env["r"] == "line1\nline2\n"

def test_dedent_no_trailing_newline_unaffected(monkeypatch):
    env = run(
        'import textwrap\nr = textwrap.dedent("    line1\\n    line2")',
        monkeypatch,
    )
    assert env["r"] == "line1\nline2"

def test_indent(monkeypatch):
    env = run("""import textwrap
nl = chr(10)
r = textwrap.indent("a" + nl + "b", "  ")
""", monkeypatch)
    assert "  a" in env["r"]

def test_indent_predicate_single_arg(monkeypatch):
    # predicate must be called with a single argument (the line text),
    # matching real Python's textwrap.indent(text, prefix, predicate)
    # signature - not (index, line).
    env = run("""import textwrap
nl = chr(10)
def only_b(line):
    return line == "b"
r = textwrap.indent("a" + nl + "b", ">>", only_b)
""", monkeypatch)
    lines = env["r"].split(chr(10))
    assert lines[0] == "a"
    assert lines[1] == ">>b"

def test_dedent(monkeypatch):
    env = run("""import textwrap
nl = chr(10)
r = textwrap.dedent("    a" + nl + "    b")
starts_with_a = r[0] == "a"
""", monkeypatch)
    assert env["starts_with_a"] is True

def test_sm_create(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["idle", "active"], "idle", {"idle": {"start": "active"}})
c = sm.current()
""", monkeypatch)
    assert env["c"] == "idle"

def test_sm_transition(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["idle", "active"], "idle", {"idle": {"start": "active"}})
ok = sm.transition("start")
c = sm.current()
""", monkeypatch)
    assert env["ok"] is True and env["c"] == "active"

def test_sm_invalid(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["idle"], "idle", {"idle": {"start": "active"}})
ok = sm.transition("stop")
""", monkeypatch)
    assert env["ok"] is False

def test_sm_can(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["idle", "active"], "idle", {"idle": {"start": "active"}})
c1 = sm.can("start")
c2 = sm.can("stop")
""", monkeypatch)
    assert env["c1"] is True and env["c2"] is False

def test_sm_is_state(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["x", "y"], "x", {"x": {"fwd": "y"}})
r1 = sm.is_state("x")
sm.transition("fwd")
r2 = sm.is_state("y")
""", monkeypatch)
    assert env["r1"] is True and env["r2"] is True

def test_sm_reset_goes_to_initial_not_states_zero(monkeypatch):
    env = run("""import statemachine
sm = statemachine.create(["a", "b", "c"], "b", {"b": {"fwd": "c"}})
sm.transition("fwd")
mid = sm.current()
sm.reset()
after_reset = sm.current()
""", monkeypatch)
    assert env["mid"] == "c"
    assert env["after_reset"] == "b"
