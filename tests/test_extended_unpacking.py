"""
Tests for extended unpacking (PEP 3132)
- Multiple star expressions not allowed
- Star expressions in assignment
- Star expressions in for loops (already working via tuple patterns)
"""

def run(code):
    from el.lexer import Lexer
    from el.parser import Parser
    from el.interpreter import Interpreter
    toks = Lexer(code).lex()
    program = Parser(toks).parse()
    interp = Interpreter()
    interp.exec(program)
    return interp


class TestExtendedUnpackingBasics:
    """Test basic extended unpacking patterns"""

    def test_star_at_start(self):
        """Test *rest, a = sequence"""
        code = """
*rest, last = [1, 2, 3, 4, 5]
"""
        interp = run(code)
        assert interp.env.get("rest") == [1, 2, 3, 4]
        assert interp.env.get("last") == 5

    def test_star_at_end(self):
        """Test a, *rest = sequence"""
        code = """
first, *rest = [1, 2, 3, 4, 5]
"""
        interp = run(code)
        assert interp.env.get("first") == 1
        assert interp.env.get("rest") == [2, 3, 4, 5]

    def test_star_in_middle(self):
        """Test a, *middle, b = sequence"""
        code = """
first, *middle, last = [1, 2, 3, 4, 5]
"""
        interp = run(code)
        assert interp.env.get("first") == 1
        assert interp.env.get("middle") == [2, 3, 4]
        assert interp.env.get("last") == 5

    def test_multiple_regular_before_star(self):
        """Test a, b, *rest = sequence"""
        code = """
a, b, *rest = [1, 2, 3, 4, 5]
"""
        interp = run(code)
        assert interp.env.get("a") == 1
        assert interp.env.get("b") == 2
        assert interp.env.get("rest") == [3, 4, 5]

    def test_multiple_regular_after_star(self):
        """Test *rest, a, b = sequence"""
        code = """
*rest, a, b = [1, 2, 3, 4, 5]
"""
        interp = run(code)
        assert interp.env.get("rest") == [1, 2, 3]
        assert interp.env.get("a") == 4
        assert interp.env.get("b") == 5

    def test_star_with_empty_middle(self):
        """Test a, *middle, b with only 2 elements"""
        code = """
first, *middle, last = [1, 2]
"""
        interp = run(code)
        assert interp.env.get("first") == 1
        assert interp.env.get("middle") == []
        assert interp.env.get("last") == 2


class TestExtendedUnpackingEdgeCases:
    """Test edge cases and error conditions"""

    def test_star_captures_empty(self):
        """Test *rest captures empty list when exact match"""
        code = """
a, b, *rest = [1, 2]
"""
        interp = run(code)
        assert interp.env.get("a") == 1
        assert interp.env.get("b") == 2
        assert interp.env.get("rest") == []

    def test_star_with_strings(self):
        """Test extended unpacking with strings"""
        code = """
first, *middle, last = "hello"
"""
        interp = run(code)
        assert interp.env.get("first") == "h"
        assert interp.env.get("middle") == ["e", "l", "l"]
        assert interp.env.get("last") == "o"

    def test_star_with_tuple(self):
        """Test extended unpacking with tuple"""
        code = """
first, *middle, last = (1, 2, 3, 4)
"""
        interp = run(code)
        assert interp.env.get("first") == 1
        assert interp.env.get("middle") == [2, 3]
        assert interp.env.get("last") == 4

    def test_nested_with_star(self):
        """Test nested unpacking with star"""
        code = """
(a, *rest), b = ([1, 2, 3], 4)
"""
        interp = run(code)
        assert interp.env.get("a") == 1
        assert interp.env.get("rest") == [2, 3]
        assert interp.env.get("b") == 4


class TestExtendedUnpackingInLoops:
    """Test extended unpacking in for loops"""

    def test_for_loop_with_star(self):
        """Test for loop with star unpacking"""
        code = """
result = []
for first, *rest in [[1, 2, 3], [4, 5, 6], [7, 8, 9]]:
    result.append((first, len(rest)))
"""
        interp = run(code)
        assert interp.env.get("result") == [(1, 2), (4, 2), (7, 2)]

    def test_for_loop_star_middle(self):
        """Test for loop with star in middle"""
        code = """
result = []
for first, *middle, last in [[1, 2, 3], [4, 5, 6, 7]]:
    result.append((first, middle, last))
"""
        interp = run(code)
        assert interp.env.get("result") == [(1, [2], 3), (4, [5, 6], 7)]


class TestExtendedUnpackingInFunctions:
    """Test extended unpacking in function contexts"""

    def test_function_return_unpacking(self):
        """Test unpacking function return with star"""
        code = """
def get_list():
    return [1, 2, 3, 4, 5]

first, *middle, last = get_list()
"""
        interp = run(code)
        assert interp.env.get("first") == 1
        assert interp.env.get("middle") == [2, 3, 4]
        assert interp.env.get("last") == 5

    def test_comprehension_result_unpacking(self):
        """Test unpacking list comprehension with star"""
        code = """
first, *middle, last = [x * 2 for x in [1, 2, 3, 4]]
"""
        interp = run(code)
        assert interp.env.get("first") == 2
        assert interp.env.get("middle") == [4, 6]
        assert interp.env.get("last") == 8


class TestTrailingCommaSingleTargetUnpacking:
    """Regression test: `x, = (10,)` (a single-element tuple-unpacking
    assignment target, written with a trailing comma and no other
    name) previously crashed with "Unexpected token EQ" - the
    end-of-left-hand-side check (peek() == '=') ran only *after*
    attempting to parse another target element following the comma,
    so a comma directly followed by '=' tried to parse a target
    starting at the '=' token itself.
    """

    def test_single_element_trailing_comma_target(self):
        interp = run("""
x, = (10,)
""")
        assert interp.env.get('x') == 10

    def test_single_element_trailing_comma_target_from_list(self):
        interp = run("""
y, = [42]
""")
        assert interp.env.get('y') == 42

    def test_two_element_target_still_works(self):
        interp = run("""
a, b = (1, 2)
""")
        assert interp.env.get('a') == 1
        assert interp.env.get('b') == 2


class TestListLiteralAsAssignmentTarget:
    """Regression test: `[a, b] = ...` (a bracket/list-literal
    assignment target) is just as valid in Python as `(a, b) = ...` or
    bare `a, b = ...` - all three desugar to the same unpacking
    assignment. EL's destructuring logic only ever recognized
    TupleLiteral targets, so a bracket-literal target (anywhere in the
    target tree, including nested, and a `for` loop's own target)
    previously crashed with "Unexpected token EQ" / parse errors.
    """

    def test_flat_list_target(self):
        interp = run("""
[a, b] = [1, 2]
""")
        assert interp.env.get('a') == 1
        assert interp.env.get('b') == 2

    def test_nested_list_target(self):
        interp = run("""
[a, [b, c]] = [1, [2, 3]]
""")
        assert interp.env.get('a') == 1
        assert interp.env.get('b') == 2
        assert interp.env.get('c') == 3

    def test_list_target_with_star(self):
        interp = run("""
[a, *b] = [1, 2, 3, 4]
""")
        assert interp.env.get('a') == 1
        assert interp.env.get('b') == [2, 3, 4]

    def test_for_loop_with_list_literal_target(self):
        interp = run("""
results = []
for x, [y, z] in [(1, [2, 3]), (4, [5, 6])]:
    results.append((x, y, z))
""")
        assert interp.env.get('results') == [(1, 2, 3), (4, 5, 6)]


class TestListLiteralAsNestedUnpackElement:
    """Regression test: a list-literal sub-target appearing as one
    element of an implicit (bare comma, no parens) unpacking sequence,
    e.g. `x, [y, *z] = 1, [2, 3, 4]`, previously crashed the same way -
    _parse_unpack_target_element() (used for every element after the
    first comma) only recognized a parenthesized sub-pattern, never a
    bracket one.
    """

    def test_bare_comma_sequence_with_list_sub_target(self):
        interp = run("""
x, [y, *z] = 1, [2, 3, 4]
""")
        assert interp.env.get('x') == 1
        assert interp.env.get('y') == 2
        assert interp.env.get('z') == [3, 4]

    def test_list_target_followed_by_more_targets(self):
        interp = run("""
[a, b], c = [1, 2], 3
""")
        assert interp.env.get('a') == 1
        assert interp.env.get('b') == 2
        assert interp.env.get('c') == 3
