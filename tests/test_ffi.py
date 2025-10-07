#!/usr/bin/env python3
"""Test FFI functionality"""

from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def test_ffi_json_basic():
    """Test basic FFI with JSON module"""
    code = """
# Test py_import
json = py_import("json")

# Test JSON dumps
data = {"name": "Alice", "age": 30}
json_str = json.dumps(data)

# Test JSON loads
parsed = json.loads(json_str)
assert parsed["name"] == "Alice"
assert parsed["age"] == 30
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_type_checking():
    """Test py_type function"""
    code = """
json = py_import("json")
data = {"key": "value"}
json_str = json.dumps(data)
result = py_type(json_str)
assert result == "str"
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_dir():
    """Test py_dir function"""
    code = """
json = py_import("json")
attrs = py_dir(json)
assert "loads" in attrs
assert "dumps" in attrs
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


def test_ffi_math():
    """Test FFI with math module"""
    code = """
math = py_import("math")
result = math.sqrt(16)
assert result == 4.0
pi = math.pi
assert pi > 3.14
assert pi < 3.15
"""
    tokens = Lexer(code).lex()
    program = Parser(tokens).parse()
    interp = Interpreter()
    interp.exec(program)


if __name__ == '__main__':
    # Can still run directly for manual testing
    print("Testing FFI...")
    test_ffi_json_basic()
    print("✅ JSON test passed")
    test_ffi_type_checking()
    print("✅ Type checking test passed")
    test_ffi_dir()
    print("✅ Dir test passed")
    test_ffi_math()
    print("✅ Math test passed")
    print("\n✅ All FFI tests successful!")

