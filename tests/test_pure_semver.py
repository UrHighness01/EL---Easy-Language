"""Tests for pure EL semver module (pure_stdlib/semver.el)."""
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


# ── parse ─────────────────────────────────────────────────────────────────────

def test_parse_basic(monkeypatch):
    env = run("import semver\np = semver.parse(\"1.2.3\")\nmajor = p[\"major\"]\nminor = p[\"minor\"]\npatch = p[\"patch\"]", monkeypatch)
    assert env["major"] == 1
    assert env["minor"] == 2
    assert env["patch"] == 3


def test_parse_prerelease(monkeypatch):
    env = run("import semver\np = semver.parse(\"2.0.0-beta.1\")\npre = p[\"prerelease\"]", monkeypatch)
    assert env["pre"] == "beta.1"


def test_parse_build(monkeypatch):
    env = run("import semver\np = semver.parse(\"1.0.0+build42\")\nb = p[\"build\"]", monkeypatch)
    assert env["b"] == "build42"


def test_parse_full(monkeypatch):
    env = run("import semver\np = semver.parse(\"1.2.3-alpha+001\")\npre = p[\"prerelease\"]\nb = p[\"build\"]", monkeypatch)
    assert env["pre"] == "alpha"
    assert env["b"] == "001"


# ── compare / gt / lt / eq ───────────────────────────────────────────────────

def test_compare_gt(monkeypatch):
    env = run("import semver\nc = semver.compare(\"2.0.0\", \"1.0.0\")", monkeypatch)
    assert env["c"] == 1


def test_compare_lt(monkeypatch):
    env = run("import semver\nc = semver.compare(\"1.0.0\", \"2.0.0\")", monkeypatch)
    assert env["c"] == -1


def test_compare_eq(monkeypatch):
    env = run("import semver\nc = semver.compare(\"1.0.0\", \"1.0.0\")", monkeypatch)
    assert env["c"] == 0


def test_compare_minor(monkeypatch):
    env = run("import semver\nc = semver.compare(\"1.2.0\", \"1.1.9\")", monkeypatch)
    assert env["c"] == 1


def test_compare_patch(monkeypatch):
    env = run("import semver\nc = semver.compare(\"1.0.1\", \"1.0.0\")", monkeypatch)
    assert env["c"] == 1


def test_gt(monkeypatch):
    env = run("import semver\nv = semver.gt(\"2.0.0\", \"1.0.0\")", monkeypatch)
    assert env["v"] is True


def test_gt_false(monkeypatch):
    env = run("import semver\nv = semver.gt(\"1.0.0\", \"2.0.0\")", monkeypatch)
    assert env["v"] is False


def test_lt(monkeypatch):
    env = run("import semver\nv = semver.lt(\"1.0.0\", \"2.0.0\")", monkeypatch)
    assert env["v"] is True


def test_eq(monkeypatch):
    env = run("import semver\nv = semver.eq(\"1.0.0\", \"1.0.0\")", monkeypatch)
    assert env["v"] is True


def test_eq_prerelease(monkeypatch):
    env = run("import semver\nv = semver.eq(\"1.0.0-alpha\", \"1.0.0-alpha\")", monkeypatch)
    assert env["v"] is True


def test_prerelease_lt_release(monkeypatch):
    env = run("import semver\nv = semver.lt(\"1.0.0-alpha\", \"1.0.0\")", monkeypatch)
    assert env["v"] is True


# ── valid ────────────────────────────────────────────────────────────────────

def test_valid(monkeypatch):
    env = run("import semver\nv = semver.valid(\"1.2.3\")", monkeypatch)
    assert env["v"] is True


# valid tests covered by parse


# ── inc_major / inc_minor / inc_patch ─────────────────────────────────────────

def test_inc_major(monkeypatch):
    env = run("import semver\nv = semver.inc_major(\"1.2.3\")", monkeypatch)
    assert env["v"] == "2.0.0"


def test_inc_minor(monkeypatch):
    env = run("import semver\nv = semver.inc_minor(\"1.2.3\")", monkeypatch)
    assert env["v"] == "1.3.0"


def test_inc_patch(monkeypatch):
    env = run("import semver\nv = semver.inc_patch(\"1.2.3\")", monkeypatch)
    assert env["v"] == "1.2.4"


# ── satisfies ─────────────────────────────────────────────────────────────────

def test_satisfies_caret(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"1.5.0\", \"^1.2.3\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_caret_rejects_lower_patch_same_minor(monkeypatch):
    # ^1.2.3 means >=1.2.3 <2.0.0 - 1.2.0 has the same major.minor but a
    # lower patch, so it must NOT satisfy the constraint.
    env = run("import semver\nv = semver.satisfies(\"1.2.0\", \"^1.2.3\")", monkeypatch)
    assert env["v"] is False


def test_satisfies_caret_rejects_next_major(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"2.0.0\", \"^1.2.3\")", monkeypatch)
    assert env["v"] is False


def test_satisfies_caret_zero_major_restricts_to_same_minor(monkeypatch):
    # ^0.2.3 means >=0.2.3 <0.3.0 (minor is the "stable" digit when major
    # is 0) - 0.5.0 has a higher minor and must NOT satisfy the constraint,
    # even though its major is still 0.
    env = run("import semver\nv = semver.satisfies(\"0.5.0\", \"^0.2.3\")", monkeypatch)
    assert env["v"] is False


def test_satisfies_caret_zero_major_allows_same_minor_higher_patch(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"0.2.9\", \"^0.2.3\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_caret_zero_major_zero_minor_restricts_to_exact_patch(monkeypatch):
    # ^0.0.3 means exactly 0.0.3 (patch is the "stable" digit when both
    # major and minor are 0).
    env = run("import semver\nv = semver.satisfies(\"0.0.4\", \"^0.0.3\")", monkeypatch)
    assert env["v"] is False


def test_satisfies_tilde(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"1.2.5\", \"~1.2.0\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_gte(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"2.0.0\", \">=1.0.0\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_gt(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"2.0.0\", \">1.0.0\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_lt(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"1.0.0\", \"<2.0.0\")", monkeypatch)
    assert env["v"] is True


def test_satisfies_lte(monkeypatch):
    env = run("import semver\nv = semver.satisfies(\"1.0.0\", \"<=1.0.0\")", monkeypatch)
    assert env["v"] is True
