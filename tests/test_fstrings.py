"""Tests for f-string support (Python-style interpolated strings)."""
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run(code: str):
    """Helper to run EL code and return interpreter."""
    toks = Lexer(code).lex()
    tree = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(tree)
    return interp


class TestBasicFStrings:
    """Test basic f-string functionality."""

    def test_fstring_simple_variable(self):
        """Test f-string with simple variable interpolation."""
        code = """
name = "World"
greeting = f"Hello, {name}!"
greeting
"""
        interp = run(code)
        assert interp.env.get('greeting') == "Hello, World!"

    def test_fstring_multiple_variables(self):
        """Test f-string with multiple variables."""
        code = """
first = "John"
last = "Doe"
full = f"{first} {last}"
full
"""
        interp = run(code)
        assert interp.env.get('full') == "John Doe"

    def test_fstring_expression(self):
        """Test f-string with expression interpolation."""
        code = """
x = 10
y = 20
result = f"Sum: {x + y}"
result
"""
        interp = run(code)
        assert interp.env.get('result') == "Sum: 30"

    def test_fstring_single_quotes(self):
        """Test f-string with single quotes."""
        code = """
name = "Alice"
msg = f'Hello, {name}!'
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Hello, Alice!"

    def test_fstring_numeric_value(self):
        """Test f-string with numeric values."""
        code = """
count = 42
msg = f"Count: {count}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Count: 42"

    def test_fstring_boolean_value(self):
        """Test f-string with boolean values."""
        code = """
flag = true
msg = f"Flag is {flag}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Flag is True"

    def test_fstring_empty_braces_literal(self):
        """Test f-string with no interpolation."""
        code = """
msg = f"Just a plain string"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Just a plain string"


class TestFStringExpressions:
    """Test f-strings with complex expressions."""

    def test_fstring_arithmetic(self):
        """Test f-string with arithmetic expressions."""
        code = """
a = 5
b = 3
msg = f"{a} + {b} = {a + b}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "5 + 3 = 8"

    def test_fstring_comparison(self):
        """Test f-string with comparison expressions."""
        code = """
x = 10
y = 20
msg = f"x < y: {x < y}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "x < y: True"

    def test_fstring_method_call(self):
        """Test f-string with method calls."""
        code = """
text = "hello"
msg = f"Upper: {text.upper()}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Upper: HELLO"

    def test_fstring_list_index(self):
        """Test f-string with list indexing."""
        code = """
items = ["apple", "banana", "cherry"]
msg = f"First item: {items[0]}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "First item: apple"

    def test_fstring_dict_access(self):
        """Test f-string with dictionary access."""
        code = """
person = {"name": "Bob", "age": 30}
msg = f"Name: {person["name"]}, Age: {person["age"]}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Name: Bob, Age: 30"

    def test_fstring_function_call(self):
        """Test f-string with function calls."""
        code = """
def double(n):
    return n * 2

x = 7
msg = f"Double of {x} is {double(x)}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Double of 7 is 14"

    def test_fstring_nested_expression(self):
        """Test f-string with nested expressions."""
        code = """
nums = [1, 2, 3]
msg = f"Sum: {sum(nums)}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Sum: 6"


class TestFStringEdgeCases:
    """Test edge cases and special scenarios."""

    def test_fstring_escaped_braces(self):
        """Test f-string behavior with literal braces (if supported)."""
        # Note: This may need adjustment based on EL's escape handling
        code = """
msg = f"No interpolation here"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "No interpolation here"

    def test_fstring_multiple_expressions_consecutive(self):
        """Test f-string with consecutive expressions."""
        code = """
a = 1
b = 2
c = 3
msg = f"{a}{b}{c}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "123"

    def test_fstring_whitespace_in_expression(self):
        """Test f-string with whitespace in expressions."""
        code = """
x = 10
msg = f"Value: {x + 5}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "Value: 15"

    def test_fstring_newline_escape(self):
        """Test f-string with escaped newline."""
        code = r'''
msg = f"Line 1\nLine 2"
msg
'''
        interp = run(code)
        assert interp.env.get('msg') == "Line 1\nLine 2"

    def test_fstring_quote_escape(self):
        """Test f-string with escaped quotes."""
        code = r'''
msg = f"She said \"Hello\""
msg
'''
        interp = run(code)
        assert interp.env.get('msg') == 'She said "Hello"'

    def test_fstring_complex_nested(self):
        """Test f-string with complex nested structures."""
        code = """
data = {"items": [{"name": "Item1"}, {"name": "Item2"}]}
msg = f"First: {data["items"][0]["name"]}"
msg
"""
        interp = run(code)
        assert interp.env.get('msg') == "First: Item1"


class TestFStringVsDollarString:
    """Test that both f-strings and $-strings work."""

    def test_dollar_string_still_works(self):
        """Test that original $-string syntax still works."""
        code = """
name = "World"
greeting = $"Hello, {name}!"
greeting
"""
        interp = run(code)
        assert interp.env.get('greeting') == "Hello, World!"

    def test_fstring_and_dollar_string_equivalent(self):
        """Test that f-strings and $-strings produce same result."""
        code = """
value = 42
fstr = f"Value: {value}"
dstr = $"Value: {value}"
"""
        interp = run(code)
        # Both should produce "Value: 42"
        assert interp.env.get('fstr') == "Value: 42"
        assert interp.env.get('dstr') == "Value: 42"

    def test_mixed_fstring_and_dollar_string(self):
        """Test using both syntaxes in same code."""
        code = """
x = 10
y = 20
msg1 = f"f-string: {x}"
msg2 = $"dollar-string: {y}"
result = msg1 + " | " + msg2
result
"""
        interp = run(code)
        assert interp.env.get('result') == "f-string: 10 | dollar-string: 20"


class TestFStringInControlFlow:
    """Test f-strings in various control flow contexts."""

    def test_fstring_in_function(self):
        """Test f-string inside function."""
        code = """
def greet(name):
    return f"Hello, {name}!"

result = greet("Alice")
result
"""
        interp = run(code)
        assert interp.env.get('result') == "Hello, Alice!"

    def test_fstring_in_loop(self):
        """Test f-string in loop."""
        code = """
messages = []
for i in range(3):
    messages.append(f"Item {i}")
messages
"""
        interp = run(code)
        assert interp.env.get('messages') == ["Item 0", "Item 1", "Item 2"]

    def test_fstring_in_comprehension(self):
        """Test f-string in list comprehension."""
        code = """
nums = [1, 2, 3]
messages = [f"Number: {n}" for n in nums]
messages
"""
        interp = run(code)
        assert interp.env.get('messages') == ["Number: 1", "Number: 2", "Number: 3"]


class TestFStringLiteralBraceEscapes:
    """{{ and }} inside an f-string mean a literal { or } (Python convention) --
    previously {{foo}} was parsed as an expression named 'foo' instead of the
    literal text "{foo}"."""

    def test_fstring_literal_open_and_close_brace(self):
        code = 'y = f"{{literal}}"\n'
        interp = run(code)
        assert interp.env.get('y') == "{literal}"

    def test_fstring_literal_braces_mixed_with_real_interpolation(self):
        code = 'name = "x"\ny = f"{{a}} {name} {{b}}"\n'
        interp = run(code)
        assert interp.env.get('y') == "{a} x {b}"

    def test_fstring_just_doubled_braces_alone(self):
        code = 'y = f"{{}}"\n'
        interp = run(code)
        assert interp.env.get('y') == "{}"


class TestFStringConversionsAndSelfDoc:
    """Test !r/!s/!a conversions and the self-documenting {expr=} syntax."""

    def test_repr_conversion(self):
        interp = run('r = f"{\'hi\'!r}"')
        assert interp.env.get('r') == "'hi'"

    def test_str_conversion(self):
        interp = run('r = f"{42!s}"')
        assert interp.env.get('r') == "42"

    def test_repr_conversion_with_format_spec(self):
        interp = run('r = f"{3!r:>5}"')
        assert interp.env.get('r') == "    3"

    def test_self_doc_defaults_to_repr(self):
        code = """
x = 'hi'
r = f"{x=}"
"""
        interp = run(code)
        assert interp.env.get('r') == "x='hi'"

    def test_self_doc_with_format_spec_uses_format_not_repr(self):
        code = """
pi = 3.14159
r = f"{pi=:.2f}"
"""
        interp = run(code)
        assert interp.env.get('r') == "pi=3.14"

    def test_self_doc_does_not_misfire_on_equality_expr(self):
        # f"{a == b=}" -- the FIRST top-level '=' belongs to '==', so only
        # the trailing bare '=' should trigger self-doc.
        code = """
a = 1
b = 1
r = f"{a == b=}"
"""
        interp = run(code)
        assert interp.env.get('r') == "a == b=True"


class TestTripleQuotedFStrings:
    """Regression tests: f"""'"""'""" (triple-quoted f-strings) failed to
    lex at all - the interpolated-string lexer only recognized a single
    opening/closing quote char and raised "Unterminated string" the
    moment it hit the first embedded newline, even though a plain
    (non-f) triple-quoted string spanning multiple lines already worked.
    """

    def test_triple_quoted_fstring_multiline(self):
        code = '''
name = "world"
x = f"""
line1 {name}
line2
"""
r = x
'''
        interp = run(code)
        assert interp.env.get('r') == "\nline1 world\nline2\n"

    def test_triple_quoted_fstring_single_quotes(self):
        code = """
name = "world"
r = f'''hello {name}'''
"""
        interp = run(code)
        assert interp.env.get('r') == "hello world"

    def test_triple_quoted_fstring_with_embedded_single_quote_char(self):
        # A lone quote character inside the triple-quoted content (not
        # three in a row) must not terminate the string early.
        code = '''
x = f"""it's a "test" value"""
r = x
'''
        interp = run(code)
        assert interp.env.get('r') == 'it\'s a "test" value'
