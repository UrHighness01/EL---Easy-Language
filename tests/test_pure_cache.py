"""Tests for pure EL cache module (pure_stdlib/cache.el)."""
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


def test_lru_create(monkeypatch):
    env = run("import cache\nc = cache.LRU(10)\ns = c.size()", monkeypatch)
    assert env["s"] == 0


def test_lru_put_get(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nc.put(\"k\", \"v\")\nv = c.get(\"k\")", monkeypatch)
    assert env["v"] == "v"


def test_lru_get_default(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nv = c.get(\"missing\", \"def\")", monkeypatch)
    assert env["v"] == "def"


def test_lru_has(monkeypatch):
    env = run("import cache\nc = cache.LRU(3)\nc.put(\"x\", 1)\nh1 = c.has(\"x\")\nh2 = c.has(\"y\")", monkeypatch)
    assert env["h1"] is True
    assert env["h2"] is False


def test_lru_size(monkeypatch):
    env = run("import cache\nc = cache.LRU(10)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\ns = c.size()", monkeypatch)
    assert env["s"] == 2


def test_lru_eviction(monkeypatch):
    env = run("import cache\nc = cache.LRU(2)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\nc.put(\"c\", 3)\nh1 = c.has(\"a\")\nh2 = c.has(\"b\")\nh3 = c.has(\"c\")\ns = c.size()", monkeypatch)
    assert env["h1"] is False
    assert env["h2"] is True
    assert env["h3"] is True
    assert env["s"] == 2


def test_lru_move_to_front(monkeypatch):
    env = run("import cache\nc = cache.LRU(3)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\nc.put(\"c\", 3)\nc.get(\"a\")\nc.put(\"d\", 4)\nh1 = c.has(\"b\")\nh2 = c.has(\"a\")", monkeypatch)
    assert env["h1"] is False  # 'b' was LRU, evicted
    assert env["h2"] is True   # 'a' was accessed, kept


def test_lru_clear(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\nc.clear()\ns = c.size()\nh = c.has(\"a\")", monkeypatch)
    assert env["s"] == 0
    assert env["h"] is False


def test_lru_keys(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\nks = c.keys()\ncnt = len(ks)", monkeypatch)
    assert env["cnt"] == 2


def test_lru_values(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nc.put(\"a\", 1)\nc.put(\"b\", 2)\nvs = c.values()\ncnt = len(vs)", monkeypatch)
    assert env["cnt"] == 2


def test_lru_items(monkeypatch):
    env = run("import cache\nc = cache.LRU(5)\nc.put(\"a\", 1)\nit = c.items()\ncnt = len(it)", monkeypatch)
    assert env["cnt"] == 1


def test_lru_update_existing(monkeypatch):
    env = run("import cache\nc = cache.LRU(3)\nc.put(\"k\", 1)\nc.put(\"k\", 2)\nv = c.get(\"k\")", monkeypatch)
    assert env["v"] == 2


def test_lru_maxsize_zero(monkeypatch):
    env = run("import cache\nc = cache.LRU(0)\nc.put(\"k\", 1)\ns = c.size()", monkeypatch)
    assert env["s"] == 0  # Zero-sized cache holds nothing
