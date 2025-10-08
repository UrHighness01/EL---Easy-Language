# Tests for pure_json module
import pure_json

def test_parse_string():
    result = pure_json.loads("\"hello\"")
    assert result == "hello"
    print("✓ test_parse_string")

def test_parse_number_int():
    result = pure_json.loads("42")
    assert result == 42
    print("✓ test_parse_number_int")

def test_parse_number_float():
    result = pure_json.loads("3.14")
    assert result == 3.14
    print("✓ test_parse_number_float")

def test_parse_boolean():
    assert pure_json.loads("true") == true
    assert pure_json.loads("false") == false
    print("✓ test_parse_boolean")

def test_parse_null():
    result = pure_json.loads("null")
    assert result == null
    print("✓ test_parse_null")

def test_parse_array():
    result = pure_json.loads("[1, 2, 3]")
    assert len(result) == 3
    assert result[0] == 1
    assert result[2] == 3
    print("✓ test_parse_array")

def test_parse_object():
    result = pure_json.loads("{\"name\": \"Alice\", \"age\": 30}")
    assert result["name"] == "Alice"
    assert result["age"] == 30
    print("✓ test_parse_object")

def test_parse_nested():
    json_str = "{\"users\": [{\"name\": \"Bob\"}, {\"name\": \"Carol\"}]}"
    result = pure_json.loads(json_str)
    assert len(result["users"]) == 2
    assert result["users"][0]["name"] == "Bob"
    print("✓ test_parse_nested")

def test_parse_escape_sequences():
    result = pure_json.loads("\"hello\\nworld\\t!\"")
    assert "\n" in result
    assert "\t" in result
    print("✓ test_parse_escape_sequences")

def test_dumps_string():
    result = pure_json.dumps("hello", 0)
    assert result == "\"hello\""
    print("✓ test_dumps_string")

def test_dumps_number():
    assert pure_json.dumps(42, 0) == "42"
    assert pure_json.dumps(3.14, 0) == "3.14"
    print("✓ test_dumps_number")

def test_dumps_boolean():
    assert pure_json.dumps(true, 0) == "true"
    assert pure_json.dumps(false, 0) == "false"
    print("✓ test_dumps_boolean")

def test_dumps_null():
    result = pure_json.dumps(null, 0)
    assert result == "null"
    print("✓ test_dumps_null")

def test_dumps_array():
    result = pure_json.dumps([1, 2, 3], 0)
    assert result == "[1,2,3]"
    print("✓ test_dumps_array")

def test_dumps_object():
    obj = {}
    obj["name"] = "Alice"
    obj["age"] = 30
    result = pure_json.dumps(obj, 0)
    assert "\"name\":\"Alice\"" in result
    assert "\"age\":30" in result
    print("✓ test_dumps_object")

def test_dumps_indent():
    result = pure_json.dumps([1, 2], 2)
    assert "\n" in result
    print("✓ test_dumps_indent")

def test_roundtrip():
    obj = {}
    obj["name"] = "Test"
    obj["values"] = [1, 2, 3]
    json_str = pure_json.dumps(obj, 0)
    parsed = pure_json.loads(json_str)
    assert parsed["name"] == "Test"
    assert len(parsed["values"]) == 3
    print("✓ test_roundtrip")

def test_empty_collections():
    assert pure_json.loads("[]") == []
    assert pure_json.loads("{}") == {}
    assert pure_json.dumps([], 0) == "[]"
    assert pure_json.dumps({}, 0) == "{}"
    print("✓ test_empty_collections")

def run_all():
    test_parse_string()
    test_parse_number_int()
    test_parse_number_float()
    test_parse_boolean()
    test_parse_null()
    test_parse_array()
    test_parse_object()
    test_parse_nested()
    test_parse_escape_sequences()
    test_dumps_string()
    test_dumps_number()
    test_dumps_boolean()
    test_dumps_null()
    test_dumps_array()
    test_dumps_object()
    test_dumps_indent()
    test_roundtrip()
    test_empty_collections()
    print("\n✅ All pure_json tests passed!")

run_all()
