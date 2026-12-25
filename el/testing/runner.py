"""
Test runner for EL testing framework
"""

import time
import io
import sys
from contextlib import redirect_stdout, redirect_stderr
from typing import List
from .models import TestFunction, TestResult, TestResults
from el.lexer import Lexer
from el.parser import Parser
from el.interpreter import Interpreter, RuntimeErrorEL


class TestRunner:
    """Executes EL tests and collects results"""

    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    def run_test(self, test: TestFunction) -> TestResult:
        """
        Run a single test function.

        Args:
            test: TestFunction to execute

        Returns:
            TestResult with outcome
        """
        start_time = time.time()

        try:
            # Parse and load the entire test file
            with open(test.file_path, 'r', encoding='utf-8') as f:
                code = f.read()

            lexer = Lexer(code)
            tokens = lexer.lex()
            parser = Parser(tokens)
            ast = parser.parse()

            # Create isolated interpreter
            interp = Interpreter()

            # Capture output
            stdout_capture = io.StringIO()
            stderr_capture = io.StringIO()

            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                # Execute the file (defines functions)
                interp.exec(ast)

                # Now call the specific test function
                test_func = interp.env.get(test.name)
                if callable(test_func):
                    # Call the test function
                    test_func(interp, [])
                else:
                    raise RuntimeErrorEL(f"{test.name} is not callable")

            # Test passed
            duration = time.time() - start_time
            return TestResult(
                test=test,
                status="passed",
                duration=duration
            )

        except AssertionError as e:
            # Assertion failed
            duration = time.time() - start_time
            return TestResult(
                test=test,
                status="failed",
                duration=duration,
                error_message=str(e) or "Assertion failed",
                traceback=self._format_exception(e)
            )

        except RuntimeErrorEL as e:
            # Check if this is an assertion failure - via el_pytype
            # (set to the real AssertionError type by the interpreter's
            # own `assert` handling), not fragile message-text matching,
            # since a bare `assert cond` (no message) now raises with an
            # empty message just like real Python's AssertionError, with
            # no "Assertion failed"/"assert" substring to match against.
            duration = time.time() - start_time
            error_msg = str(e)
            if getattr(e, 'el_pytype', None) is AssertionError:
                status = "failed"
            else:
                status = "error"

            return TestResult(
                test=test,
                status=status,
                duration=duration,
                error_message=error_msg,
                traceback=self._format_exception(e)
            )

        except Exception as e:
            # Unexpected error
            duration = time.time() - start_time
            return TestResult(
                test=test,
                status="error",
                duration=duration,
                error_message=f"{type(e).__name__}: {e}",
                traceback=self._format_exception(e)
            )

    def run_all(self, tests: List[TestFunction]) -> TestResults:
        """
        Run all tests and collect results.

        Args:
            tests: List of TestFunction objects

        Returns:
            TestResults with all outcomes
        """
        results = TestResults()

        for test in tests:
            result = self.run_test(test)
            results.add(result)

            if self.verbose:
                print(f"  {result}")

        return results

    def _format_exception(self, exc: Exception) -> str:
        """Format exception for display"""
        import traceback
        return ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
