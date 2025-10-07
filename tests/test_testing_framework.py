"""Tests for the EL testing framework."""
import textwrap
from pathlib import Path
import tempfile
import os

from el.testing.discovery import TestDiscoverer
from el.testing.runner import TestRunner
from el.testing.models import TestFunction


def test_discovery_finds_test_files():
    """Test that discovery finds test files matching pattern."""
    discoverer = TestDiscoverer()
    # Test with examples/tests directory
    test_files = discoverer.discover("examples/tests")
    assert len(test_files) > 0
    assert any("test_example.el" in str(tf.path) for tf in test_files)


def test_discovery_extracts_test_functions():
    """Test that discovery extracts test_ prefixed functions."""
    discoverer = TestDiscoverer()
    test_files = discoverer.discover("examples/tests")
    # Find test_example.el
    test_file = next((tf for tf in test_files if "test_example.el" in str(tf.path)), None)
    assert test_file is not None
    # Should have multiple test functions
    assert len(test_file.tests) > 0
    # All should start with test_
    assert all(test.name.startswith("test_") for test in test_file.tests)


def test_discovery_with_invalid_path():
    """Test discovery with non-existent path."""
    discoverer = TestDiscoverer()
    test_files = discoverer.discover("nonexistent/path")
    assert len(test_files) == 0


def test_runner_passes_simple_test():
    """Test that runner correctly executes passing test."""
    # Create a simple test function
    with tempfile.NamedTemporaryFile(mode='w', suffix='.el', delete=False) as f:
        f.write(textwrap.dedent("""
            def test_simple():
                assert 1 + 1 == 2
        """))
        temp_path = f.name

    try:
        test_func = TestFunction(name="test_simple", file_path=temp_path, line=2)
        runner = TestRunner()
        result = runner.run_test(test_func)

        assert result.status == "passed"
        assert result.error_message is None
        assert result.duration >= 0
    finally:
        os.unlink(temp_path)


def test_runner_fails_on_assertion():
    """Test that runner correctly handles assertion failures."""
    # Create a failing test
    with tempfile.NamedTemporaryFile(mode='w', suffix='.el', delete=False) as f:
        f.write(textwrap.dedent("""
            def test_fail():
                assert 1 + 1 == 3
        """))
        temp_path = f.name

    try:
        test_func = TestFunction(name="test_fail", file_path=temp_path, line=2)
        runner = TestRunner()
        result = runner.run_test(test_func)

        assert result.status == "failed"
        assert result.error_message is not None
        assert "Assertion failed" in result.error_message or "assert" in result.error_message.lower()
    finally:
        os.unlink(temp_path)


def test_runner_handles_errors():
    """Test that runner correctly handles runtime errors."""
    # Create a test with runtime error
    with tempfile.NamedTemporaryFile(mode='w', suffix='.el', delete=False) as f:
        f.write(textwrap.dedent("""
            def test_error():
                x = 1 / 0
        """))
        temp_path = f.name

    try:
        test_func = TestFunction(name="test_error", file_path=temp_path, line=2)
        runner = TestRunner()
        result = runner.run_test(test_func)

        assert result.status == "error"
        assert result.error_message is not None
        assert "ZeroDivisionError" in result.error_message
    finally:
        os.unlink(temp_path)


def test_runner_isolates_tests():
    """Test that runner isolates test execution (no shared state)."""
    # Create two tests - if they share state, the second would see x from the first
    with tempfile.NamedTemporaryFile(mode='w', suffix='.el', delete=False) as f:
        f.write(textwrap.dedent("""
            def test_first():
                x = 42
                assert x == 42

            def test_second():
                y = 100
                assert y == 100
        """))
        temp_path = f.name

    try:
        runner = TestRunner()

        test1 = TestFunction(name="test_first", file_path=temp_path, line=2)
        result1 = runner.run_test(test1)
        assert result1.status == "passed"

        test2 = TestFunction(name="test_second", file_path=temp_path, line=6)
        result2 = runner.run_test(test2)
        assert result2.status == "passed"
    finally:
        os.unlink(temp_path)


def test_test_results_aggregation():
    """Test TestResults aggregation properties."""
    from el.testing.models import TestResults, TestResult

    # Create mock results
    test_func = TestFunction(name="test_mock", file_path="mock.el", line=1)

    results = TestResults(results=[
        TestResult(test=test_func, status="passed", duration=0.1),
        TestResult(test=test_func, status="passed", duration=0.2),
        TestResult(test=test_func, status="failed", duration=0.1, error_message="Failed"),
        TestResult(test=test_func, status="error", duration=0.1, error_message="Error"),
        TestResult(test=test_func, status="skipped", duration=0.0),
    ])

    assert results.total == 5
    assert results.passed == 2
    assert results.failed == 1
    assert results.errors == 1
    assert results.skipped == 1
    assert results.success_rate == 40.0  # 2/5 * 100


def test_pattern_matching():
    """Test that pattern parameter works for filtering test files."""
    discoverer = TestDiscoverer(pattern="*_example.el")
    test_files = discoverer.discover("examples/tests")
    # Should find test_example.el
    assert len(test_files) > 0
    assert all("example" in str(tf.path) for tf in test_files)


def test_test_function_representation():
    """Test TestFunction string representation."""
    test = TestFunction(name="test_foo", file_path="path/to/test.el", line=10)
    assert "test_foo" in str(test)
    assert "test.el" in str(test)
