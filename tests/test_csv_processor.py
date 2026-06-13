"""Tests for csv_processor.el example program."""
from __future__ import annotations
from pathlib import Path
from el.interpreter import Interpreter
from el.lexer import Lexer
from el.parser import Parser


def run_file(filepath: str, code: str, monkeypatch):
    """Load an EL file then run extra code in the same interpreter."""
    monkeypatch.setenv("EL_PURE_STDLIB", "1")
    interp = Interpreter()

    # Load the csv_processor source into interpreter
    source = Path(filepath).read_text(encoding="utf-8")
    lexer = Lexer(source)
    tokens = lexer.lex()
    parser = Parser(tokens)
    ast = parser.parse()
    interp.exec(ast)

    # Now run test code with access to csv_processor functions
    lexer2 = Lexer(code)
    tokens2 = lexer2.lex()
    parser2 = Parser(tokens2)
    ast2 = parser2.parse()
    interp.exec(ast2)
    return interp.env.values


EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"
CSV_PATH = str(EXAMPLES_DIR / "csv_processor.el")


# ── select_columns ────────────────────────────────────────────────────────────

def test_select_columns_all(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice", "age": "30", "dept": "Eng"}]
result = select_columns(rows, "")
count = len(result)
""", monkeypatch)
    assert env["count"] == 1


def test_select_columns_specific(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice", "age": "30", "dept": "Eng"}]
result = select_columns(rows, "name,age")
has_name = "name" in result[0]
has_age = "age" in result[0]
has_dept = "dept" in result[0]
""", monkeypatch)
    assert env["has_name"] is True
    assert env["has_age"] is True
    assert env["has_dept"] is False


# ── parse_condition ───────────────────────────────────────────────────────────

def test_parse_condition_eq(monkeypatch):
    env = run_file(CSV_PATH, """
c = parse_condition("age=30")
col = c[0]
op = c[1]
val = c[2]
""", monkeypatch)
    assert env["col"] == "age"
    assert env["op"] == "="
    assert env["val"] == "30"


def test_parse_condition_gt(monkeypatch):
    env = run_file(CSV_PATH, """
c = parse_condition("age>25")
""", monkeypatch)
    assert env["c"][0] == "age"
    assert env["c"][1] == ">"
    assert env["c"][2] == "25"


def test_parse_condition_gte(monkeypatch):
    env = run_file(CSV_PATH, """
c = parse_condition("score>=90")
""", monkeypatch)
    assert env["c"][0] == "score"
    assert env["c"][2] == "90"


def test_parse_condition_empty(monkeypatch):
    env = run_file(CSV_PATH, """
c = parse_condition("")
col = c[0]
""", monkeypatch)
    assert env["col"] is None


# ── matches_condition ─────────────────────────────────────────────────────────

def test_matches_eq_true(monkeypatch):
    env = run_file(CSV_PATH, """
row = {"name": "Alice", "age": "30"}
r = matches_condition(row, "age", "=", "30")
""", monkeypatch)
    assert env["r"] is True


def test_matches_eq_false(monkeypatch):
    env = run_file(CSV_PATH, """
row = {"name": "Alice", "age": "30"}
r = matches_condition(row, "age", "=", "31")
""", monkeypatch)
    assert env["r"] is False


def test_matches_gt(monkeypatch):
    env = run_file(CSV_PATH, """
row = {"age": "30"}
r1 = matches_condition(row, "age", ">", "25")
r2 = matches_condition(row, "age", ">", "35")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False


def test_matches_lt(monkeypatch):
    env = run_file(CSV_PATH, """
row = {"age": "30"}
r1 = matches_condition(row, "age", "<", "35")
r2 = matches_condition(row, "age", "<", "25")
""", monkeypatch)
    assert env["r1"] is True
    assert env["r2"] is False


def test_matches_null(monkeypatch):
    env = run_file(CSV_PATH, """
row = {"name": "Alice"}
r = matches_condition(row, null, null, null)
""", monkeypatch)
    assert env["r"] is True


# ── filter_rows ───────────────────────────────────────────────────────────────

def test_filter_rows(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "20"}, {"name": "Carol", "age": "35"}]
result = filter_rows(rows, "age", ">", "25")
count = len(result)
first = result[0]["name"]
second = result[1]["name"]
""", monkeypatch)
    assert env["count"] == 2
    assert env["first"] == "Alice"
    assert env["second"] == "Carol"


def test_filter_rows_none(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"age": "10"}]
result = filter_rows(rows, "age", ">", "25")
count = len(result)
""", monkeypatch)
    assert env["count"] == 0


# ── sort_rows ─────────────────────────────────────────────────────────────────

def test_sort_asc(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Carol"}, {"name": "Alice"}, {"name": "Bob"}]
result = sort_rows(rows, "name", false)
first = result[0]["name"]
last = result[2]["name"]
""", monkeypatch)
    assert env["first"] == "Alice"
    assert env["last"] == "Carol"


def test_sort_desc(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice"}, {"name": "Carol"}, {"name": "Bob"}]
result = sort_rows(rows, "name", true)
first = result[0]["name"]
last = result[2]["name"]
""", monkeypatch)
    assert env["first"] == "Carol"
    assert env["last"] == "Alice"


def test_sort_numeric(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"age": "30"}, {"age": "20"}, {"age": "40"}]
result = sort_rows(rows, "age", false)
first = result[0]["age"]
last = result[2]["age"]
""", monkeypatch)
    assert env["first"] == "20"
    assert env["last"] == "40"


# ── aggregate ─────────────────────────────────────────────────────────────────

def test_aggregate_count_by(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"dept": "Eng"}, {"dept": "Eng"}, {"dept": "Sales"}]
result = aggregate(rows, "count", "dept")
count = len(result)
""", monkeypatch)
    assert env["count"] == 2


def test_aggregate_count_total(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "A"}, {"name": "B"}, {"name": "C"}]
result = aggregate(rows, "count", "")
count = len(result)
val = result[0]["count"]
""", monkeypatch)
    assert env["count"] == 1
    assert env["val"] == 3


# ── format_table ──────────────────────────────────────────────────────────────

def test_format_table(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice", "age": "30"}]
result = format_table(rows, ["name", "age"])
""", monkeypatch)
    r = env["result"]
    assert "Alice" in r
    assert "30" in r


# ── detect_delimiter ──────────────────────────────────────────────────────────

def test_detect_csv(monkeypatch):
    env = run_file(CSV_PATH, """
d = detect_delimiter("data.csv")
""", monkeypatch)
    assert env["d"] == ","


def test_detect_tsv(monkeypatch):
    env = run_file(CSV_PATH, """
d = detect_delimiter("data.tsv")
""", monkeypatch)
    assert env["d"] == "\t"


def test_detect_psv(monkeypatch):
    env = run_file(CSV_PATH, """
d = detect_delimiter("data.psv")
""", monkeypatch)
    assert env["d"] == "|"


# ── output_csv ────────────────────────────────────────────────────────────────

def test_output_csv(monkeypatch):
    env = run_file(CSV_PATH, """
rows = [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]
result = output_csv(rows, ["name", "age"], ",")
""", monkeypatch)
    r = env["result"]
    assert "Alice" in r
    assert "Bob" in r
    assert "name,age" in r
