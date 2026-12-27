# Tests for yaml module
import yaml

def test_parse_scalar_string():
    result = yaml.loads("hello")
    assert result == "hello"
    print("✓ test_parse_scalar_string")

def test_parse_scalar_number():
    result = yaml.loads("42")
    assert result == 42
    print("✓ test_parse_scalar_number")

def test_parse_scalar_bool():
    assert yaml.loads("true") == true
    assert yaml.loads("false") == false
    print("✓ test_parse_scalar_bool")

def test_parse_scalar_null():
    result = yaml.loads("null")
    assert result == null
    print("✓ test_parse_scalar_null")

def test_parse_simple_dict():
    result = yaml.loads("name: Alice\nage: 30")
    assert result["name"] == "Alice"
    assert result["age"] == 30
    print("✓ test_parse_simple_dict")

def test_parse_simple_list():
    result = yaml.loads("- apple\n- banana\n- cherry")
    assert len(result) == 3
    assert result[0] == "apple"
    assert result[2] == "cherry"
    print("✓ test_parse_simple_list")

def test_parse_nested_dict():
    yaml_str = "person:\n  name: Bob\n  age: 25"
    result = yaml.loads(yaml_str)
    assert result["person"]["name"] == "Bob"
    assert result["person"]["age"] == 25
    print("✓ test_parse_nested_dict")

def test_parse_list_of_dicts():
    yaml_str = "- name: Alice\n  age: 30\n- name: Bob\n  age: 25"
    result = yaml.loads(yaml_str)
    assert len(result) == 2
    assert result[0]["name"] == "Alice"
    assert result[1]["age"] == 25
    print("✓ test_parse_list_of_dicts")

def test_dumps_string():
    result = yaml.dumps("hello")
    assert result == "hello"
    print("✓ test_dumps_string")

def test_dumps_number():
    assert yaml.dumps(42) == "42"
    print("✓ test_dumps_number")

def test_dumps_bool():
    assert yaml.dumps(true) == "true"
    assert yaml.dumps(false) == "false"
    print("✓ test_dumps_bool")

def test_dumps_dict():
    obj = {}
    obj["name"] = "Alice"
    obj["age"] = 30
    result = yaml.dumps(obj)
    assert "name: Alice" in result
    assert "age: 30" in result
    print("✓ test_dumps_dict")

def test_dumps_list():
    result = yaml.dumps(["a", "b", "c"])
    assert "- a" in result
    assert "- b" in result
    print("✓ test_dumps_list")

def test_dumps_empty_string_value():
    obj = {}
    obj["a"] = ""
    obj["b"] = "normal"
    result = yaml.dumps(obj)
    assert "a: \"\"" in result
    back = yaml.loads(result)
    assert back["a"] == ""
    assert back["b"] == "normal"
    print("✓ test_dumps_empty_string_value")

def test_dumps_string_with_embedded_newline():
    obj = {}
    obj["a"] = "line1\nline2"
    obj["b"] = "normal"
    result = yaml.dumps(obj)
    back = yaml.loads(result)
    assert back["a"] == "line1\nline2"
    assert back["b"] == "normal"
    print("✓ test_dumps_string_with_embedded_newline")

def test_dumps_string_with_embedded_quote():
    obj = {}
    obj["a"] = "she said \"hi\" to me"
    result = yaml.dumps(obj)
    back = yaml.loads(result)
    assert back["a"] == "she said \"hi\" to me"
    print("✓ test_dumps_string_with_embedded_quote")

def test_comments():
    yaml_str = "# comment\nname: Alice\n# another comment\nage: 30"
    result = yaml.loads(yaml_str)
    assert result["name"] == "Alice"
    assert result["age"] == 30
    print("✓ test_comments")

def run_all():
    test_parse_scalar_string()
    test_parse_scalar_number()
    test_parse_scalar_bool()
    test_parse_scalar_null()
    test_parse_simple_dict()
    test_parse_simple_list()
    test_parse_nested_dict()
    test_parse_list_of_dicts()
    test_dumps_string()
    test_dumps_number()
    test_dumps_bool()
    test_dumps_dict()
    test_dumps_list()
    test_dumps_empty_string_value()
    test_dumps_string_with_embedded_newline()
    test_dumps_string_with_embedded_quote()
    test_comments()
    print("\n✅ All yaml tests passed!")

run_all()
