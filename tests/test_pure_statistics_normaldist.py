"""Regression test: statistics.NormalDist was entirely missing from
pure_stdlib/statistics.el.
"""
from __future__ import annotations
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run(code: str, monkeypatch):
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()
    interp.exec(Parser(Lexer(code).lex()).parse())
    return interp.env.values


def test_normaldist_cdf_and_pdf(monkeypatch):
    env = run("""
import statistics
nd = statistics.NormalDist(mu=0, sigma=1)
c = nd.cdf(0)
p = nd.pdf(0)
""", monkeypatch)
    assert abs(env["c"] - 0.5) < 1e-6
    assert abs(env["p"] - 0.3989422804014327) < 1e-6


def test_normaldist_from_samples(monkeypatch):
    env = run("""
import statistics
nd = statistics.NormalDist.from_samples([1,2,3,4,5])
m = nd.mean
s = nd.stdev
""", monkeypatch)
    assert abs(env["m"] - 3.0) < 1e-9
    assert abs(env["s"] - 1.5811388300841898) < 1e-6


def test_normaldist_add_and_mul(monkeypatch):
    env = run("""
import statistics
nd = statistics.NormalDist(mu=0, sigma=1)
added_mean = (nd + 1).mean
scaled_stdev = (nd * 2).stdev
""", monkeypatch)
    assert env["added_mean"] == 1
    assert env["scaled_stdev"] == 2
