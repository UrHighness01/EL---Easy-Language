"""Tests for the exception args gap: `except X as e:` should expose
`.args`, `.__cause__`, `.__context__`, `.__suppress_context__` on the
bound exception value, matching real Python semantics.

Before the fix, all binding sites did `exc_obj.get('value')` which returned
a bare string/None, so `e.args` raised "'str' object has no attribute 'args'".
"""
import textwrap
import io
import sys
import pytest
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter


def run_code(code: str):
    """Execute EL code and return captured stdout."""
    interp = Interpreter()
    dedented = textwrap.dedent(code)
    toks = Lexer(dedented).lex()
    program = Parser(toks).parse()
    old_out = sys.stdout
    sys.stdout = buf = io.StringIO()
    try:
        interp.exec(program)
    finally:
        sys.stdout = old_out
    return buf.getvalue()


def run_el(code: str):
    """Execute EL code and return captured stdout as string."""
    return run_code(code)


class TestExceptionArgs:
    """Tests for `e.args` after `except X as e:`"""

    def test_single_arg_args(self):
        """ValueError('hello') should expose e.args == ('hello',)"""
        code = """
            try:
                raise ValueError("hello")
            except ValueError as e:
                print(e.args)
        """
        result = run_el(code)
        assert "('hello',)" in result, f"Expected ('hello',) in output, got: {result}"

    def test_multi_arg_args(self):
        """ValueError('a', 'b', 3) should expose e.args == ('a', 'b', 3)"""
        code = """
            try:
                raise ValueError("a", "b", 3)
            except ValueError as e:
                print(e.args)
        """
        result = run_el(code)
        assert "('a', 'b', 3)" in result, f"Expected ('a', 'b', 3) in output, got: {result}"

    def test_no_arg_args(self):
        """ValueError() should expose e.args == ()"""
        code = """
            try:
                raise ValueError()
            except ValueError as e:
                print(e.args)
        """
        result = run_el(code)
        assert "()" in result, f"Expected () in output, got: {result}"

    def test_str_single_arg(self):
        """str(e) for a single-arg exception should return the arg as string"""
        code = """
            try:
                raise ValueError("hello")
            except ValueError as e:
                print(str(e))
        """
        result = run_el(code)
        assert "hello" in result, f"Expected 'hello' in output, got: {result}"

    def test_repr_contains_type_and_args(self):
        """repr(e) should contain the exception type and args"""
        code = """
            try:
                raise ValueError("hello")
            except ValueError as e:
                print(repr(e))
        """
        result = run_el(code)
        assert "ValueError" in result, f"Expected repr to contain ValueError, got: {result}"

    def test_type_of_e(self):
        """type(e) should be the exception class"""
        code = """
            try:
                raise ValueError("hello")
            except ValueError as e:
                print(type(e))
        """
        result = run_el(code)
        assert "ValueError" in result, f"Expected type(e) to be ValueError, got: {result}"


class TestExceptionArgsRegression:
    """Tests that existing exception behavior still works after the fix"""

    def test_str_e_still_works(self):
        """str(e) should still return the exception message for single-arg"""
        code = """
            try:
                raise ValueError("test message")
            except ValueError as e:
                print(str(e))
        """
        result = run_el(code)
        assert "test message" in result

    def test_exception_in_if(self):
        """Exception value used in conditional should still work"""
        code = """
            try:
                raise ValueError("x")
            except ValueError as e:
                if e:
                    print("truthy")
                else:
                    print("falsy")
        """
        result = run_el(code)
        assert "truthy" in result

    def test_exception_as_str_in_fstring(self):
        """f-string with exception should work"""
        code = """
            try:
                raise ValueError("hello")
            except ValueError as e:
                print(f"Error: {e}")
        """
        result = run_el(code)
        assert "Error: hello" in result


class TestExceptionCause:
    """Tests for `e.__cause__` after `except X as e:`"""

    def test_cause_from_raise_from(self):
        """`raise X from Y` should make e.__cause__ == Y"""
        code = """
            try:
                try:
                    raise ValueError("inner")
                except ValueError as inner:
                    raise RuntimeError("outer") from inner
            except RuntimeError as e:
                print(e.__cause__)
        """
        result = run_el(code)
        assert "inner" in result, f"Expected __cause__ to contain 'inner', got: {result}"


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-x'])
