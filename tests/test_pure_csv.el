# Tests for csv module
import csv

def test_parse_simple():
    text = "a,b,c\n1,2,3"
    rows = csv.reader(text, ",")
    assert len(rows) == 2
    assert rows[0] == ["a", "b", "c"]
    assert rows[1] == ["1", "2", "3"]
    print("✓ test_parse_simple")

def test_parse_quoted_fields():
    text = "name,value\n\"hello, world\",123"
    rows = csv.reader(text, ",")
    assert len(rows) == 2
    assert rows[1][0] == "hello, world"
    print("✓ test_parse_quoted_fields")

def test_parse_escaped_quotes():
    text = "field\n\"say \"\"hello\"\"\""
    rows = csv.reader(text, ",")
    assert rows[1][0] == "say \"hello\""
    print("✓ test_parse_escaped_quotes")

def test_write_simple():
    rows = [["a", "b"], ["1", "2"]]
    result = csv.writer(rows, ",")
    assert result == "a,b\n1,2"
    print("✓ test_write_simple")

def test_write_with_quotes():
    rows = [["name", "value"], ["hello, world", "123"]]
    result = csv.writer(rows, ",")
    assert "\"hello, world\"" in result
    print("✓ test_write_with_quotes")

def test_dict_reader():
    text = "name,age\nAlice,30\nBob,25"
    dicts = csv.DictReader(text, ",")
    assert len(dicts) == 2
    assert dicts[0]["name"] == "Alice"
    assert dicts[0]["age"] == "30"
    assert dicts[1]["name"] == "Bob"
    print("✓ test_dict_reader")

def test_dict_writer():
    headers = ["name", "age"]
    row1 = {}
    row1["name"] = "Alice"
    row1["age"] = "30"
    row2 = {}
    row2["name"] = "Bob"
    row2["age"] = "25"
    rows = [row1, row2]
    result = csv.DictWriter(rows, headers, ",")
    assert "Alice,30" in result
    assert "Bob,25" in result
    print("✓ test_dict_writer")

def test_count_columns():
    text = "a,b,c\n1,2,3"
    count = csv.count_columns(text, ",")
    assert count == 3
    print("✓ test_count_columns")

def test_get_column():
    text = "a,b,c\n1,2,3\n4,5,6"
    col = csv.get_column(text, 1, ",")
    assert col == ["b", "2", "5"]
    print("✓ test_get_column")

def test_get_column_by_name():
    text = "name,age,city\nAlice,30,NYC\nBob,25,LA"
    ages = csv.get_column_by_name(text, "age", ",")
    assert ages == ["30", "25"]
    print("✓ test_get_column_by_name")

def test_tsv():
    text = "a\tb\tc\n1\t2\t3"
    rows = csv.reader(text, "\t")
    assert len(rows) == 2
    assert rows[0] == ["a", "b", "c"]
    print("✓ test_tsv")

def run_all():
    test_parse_simple()
    test_parse_quoted_fields()
    test_parse_escaped_quotes()
    test_write_simple()
    test_write_with_quotes()
    test_dict_reader()
    test_dict_writer()
    test_count_columns()
    test_get_column()
    test_get_column_by_name()
    test_tsv()
    print("\n✅ All CSV tests passed!")

run_all()
