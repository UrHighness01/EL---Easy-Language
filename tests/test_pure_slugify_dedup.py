"""Tests for slugify and dedup modules."""
from __future__ import annotations
import pytest
from el.interpreter import Interpreter; from el.lexer import Lexer; from el.parser import Parser

def run(code, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter(); interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values

def test_slugify_basic(monkeypatch):
    env = run("import slugify\nr = slugify.slugify(\"Hello World\")", monkeypatch)
    assert env["r"] == "hello-world"

def test_slugify_special(monkeypatch):
    env = run("import slugify\nr = slugify.slugify(\"Hello!!! World???\")", monkeypatch)
    assert env["r"] == "hello-world"

def test_slugify_leading_trailing(monkeypatch):
    env = run("import slugify\nr = slugify.slugify(\"  Hello  \")", monkeypatch)
    assert env["r"] == "hello"

def test_camel_to_slug(monkeypatch):
    env = run("import slugify\nr = slugify.camel_to_slug(\"camelCaseString\")", monkeypatch)
    assert env["r"] == "camel-case-string"

def test_random_slug_len(monkeypatch):
    env = run("import slugify\nr = slugify.random_slug(12)\nl = len(r)", monkeypatch)
    assert env["l"] == 12

def test_random_slug_batch_has_no_collisions(monkeypatch):
    # random_slug() used to reseed from time_now() on every character
    # inside a tight loop, producing correlated output with frequent
    # collisions - same bug class as base62.random() and uuid.uuid4().
    env = run("""import slugify
results = []
i = 0
while i < 100:
    append(results, slugify.random_slug(8))
    i = i + 1
r = results
""", monkeypatch)
    results = env["r"]
    assert len(set(results)) == len(results)

def test_truncate_slug_custom_separator(monkeypatch):
    # truncate_slug() used to ignore any custom separator argument: it
    # called slugify(text) with no separator, then rstripped "-" even
    # when a different separator was requested. The result kept hyphens
    # instead of the requested separator.
    env = run("import slugify\nr = slugify.truncate_slug(\"Hello World Foo Bar\", 10, \"_\")", monkeypatch)
    assert env["r"] == "hello_worl"
    assert "-" not in env["r"]

def test_dedup_unique(monkeypatch):
    env = run("import dedup\nr = dedup.unique([1, 2, 2, 3, 1, 4])\nc = len(r)", monkeypatch)
    assert env["c"] == 4

def test_dedup_duplicates(monkeypatch):
    env = run("import dedup\nr = dedup.duplicates([1, 2, 3, 2, 4, 3])\nc = len(r)", monkeypatch)
    assert env["c"] == 2  # 2 and 3 appear more than once

def test_dedup_frequencies(monkeypatch):
    env = run("import dedup\nr = dedup.frequencies([\"a\", \"b\", \"a\", \"c\"])\nca = r[\"a\"]\ncb = r[\"b\"]", monkeypatch)
    assert env["ca"] == 2 and env["cb"] == 1

def test_dedup_compact(monkeypatch):
    env = run("import dedup\nr = dedup.compact([1, null, 2, null, 3])\nc = len(r)", monkeypatch)
    assert env["c"] == 3

def test_dedup_chunk(monkeypatch):
    env = run("import dedup\nr = dedup.chunk([1, 2, 3, 4, 5], 2)\nc = len(r)\nf = r[0]\ns = r[1]\nt = r[2]", monkeypatch)
    assert env["c"] == 3 and env["f"] == [1, 2] and env["s"] == [3, 4] and env["t"] == [5]

def test_dedup_chunk_zero_size_raises(monkeypatch):
    # chunk() with size 0 (or negative) used to never advance its index,
    # hanging forever instead of raising. Must now raise ValueError.
    with pytest.raises(Exception):
        run("import dedup\nr = dedup.chunk([1, 2, 3], 0)", monkeypatch)

def test_dedup_chunk_negative_size_raises(monkeypatch):
    with pytest.raises(Exception):
        run("import dedup\nr = dedup.chunk([1, 2, 3], -1)", monkeypatch)

def test_dedup_flatten_once(monkeypatch):
    env = run("import dedup\nr = dedup.flatten_once([[1, 2], [3], [4, 5]])\nc = len(r)", monkeypatch)
    assert env["c"] == 5
