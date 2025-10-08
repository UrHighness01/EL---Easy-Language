# Tests for toml module
import toml

def test_parse_string():
    result = toml.loads("name = \"Alice\"")
    assert result["name"] == "Alice"
    print("✓ test_parse_string")

def test_parse_number():
    result = toml.loads("age = 42")
    assert result["age"] == 42
    print("✓ test_parse_number")

def test_parse_float():
    result = toml.loads("pi = 3.14")
    assert result["pi"] == 3.14
    print("✓ test_parse_float")

def test_parse_bool():
    result = toml.loads("active = true\ninactive = false")
    assert result["active"] == true
    assert result["inactive"] == false
    print("✓ test_parse_bool")

def test_parse_array():
    result = toml.loads("numbers = [1, 2, 3]")
    assert len(result["numbers"]) == 3
    assert result["numbers"][0] == 1
    print("✓ test_parse_array")

def test_parse_section():
    toml_str = "[server]\nhost = \"localhost\"\nport = 8080"
    result = toml.loads(toml_str)
    assert result["server"]["host"] == "localhost"
    assert result["server"]["port"] == 8080
    print("✓ test_parse_section")

def test_parse_multiple_sections():
    toml_str = "[database]\nname = \"mydb\"\n\n[server]\nport = 3000"
    result = toml.loads(toml_str)
    assert result["database"]["name"] == "mydb"
    assert result["server"]["port"] == 3000
    print("✓ test_parse_multiple_sections")

def test_comments():
    toml_str = "# This is a comment\nname = \"test\"\n# Another comment"
    result = toml.loads(toml_str)
    assert result["name"] == "test"
    print("✓ test_comments")

def test_dumps_simple():
    data = {}
    data["name"] = "Alice"
    data["age"] = 30
    result = toml.dumps(data)
    assert "name = \"Alice\"" in result
    assert "age = 30" in result
    print("✓ test_dumps_simple")

def test_dumps_section():
    data = {}
    server = {}
    server["host"] = "localhost"
    server["port"] = 8080
    data["server"] = server
    result = toml.dumps(data)
    assert "[server]" in result
    assert "host = \"localhost\"" in result
    print("✓ test_dumps_section")

def test_dumps_array():
    data = {}
    data["items"] = [1, 2, 3]
    result = toml.dumps(data)
    assert "[1, 2, 3]" in result
    print("✓ test_dumps_array")

def run_all():
    test_parse_string()
    test_parse_number()
    test_parse_float()
    test_parse_bool()
    test_parse_array()
    test_parse_section()
    test_parse_multiple_sections()
    test_comments()
    test_dumps_simple()
    test_dumps_section()
    test_dumps_array()
    print("\n✅ All toml tests passed!")

run_all()
