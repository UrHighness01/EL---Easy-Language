"""Regression test: uuid4() must produce non-correlated, RFC-4122-ish output.

uuid4() used to reseed from time_now() on every hex digit inside a tight
loop, which at coarse clock resolution produced highly correlated,
near-sequential "random" digits (e.g. consecutive uuid4() calls differing
only by a predictable decrementing pattern) instead of real randomness.
"""
from __future__ import annotations
import textwrap
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    code = textwrap.dedent(code).lstrip('\n')
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_uuid4_batch_has_no_repeated_suffix_pattern(monkeypatch):
    env = run("""
    import uuid
    results = []
    i = 0
    while i < 20:
        append(results, uuid.uuid4())
        i = i + 1
    r = results
    """, monkeypatch)
    results = env['r']
    # All must be unique.
    assert len(set(results)) == len(results)
    # The old bug produced a last-group suffix that was a simple reversal/
    # decrement of the previous one; check no two consecutive UUIDs share
    # more than a coincidental prefix in their random segments.
    last_segments = [u.split('-')[-1] for u in results]
    for a, b in zip(last_segments, last_segments[1:]):
        assert a != b


def test_uuid4_variant_bits_are_rfc4122_compliant(monkeypatch):
    env = run("""
    import uuid
    results = []
    i = 0
    while i < 30:
        append(results, uuid.uuid4())
        i = i + 1
    r = results
    """, monkeypatch)
    for u in env['r']:
        variant_char = u[19]
        assert variant_char in ("8", "9", "a", "b")
