"""
Test reporters for EL testing framework
"""

import json
from abc import ABC, abstractmethod
from typing import Dict, Any
from .models import TestResults, TestResult


class TestReporter(ABC):
    """Base class for test reporters"""

    @abstractmethod
    def report(self, results: TestResults) -> str:
        """Generate report from test results"""
        pass


class ConsoleReporter(TestReporter):
    """Console output reporter with colors"""

    def __init__(self, verbose: bool = False, use_colors: bool = True):
        self.verbose = verbose
        self.use_colors = use_colors

    def report(self, results: TestResults) -> str:
        """Generate console report"""
        lines = []

        # Header
        lines.append("")
        lines.append("=" * 70)

        # Test results
        if self.verbose or results.failed_tests:
            lines.append("")
            for result in results.results:
                status_str = self._format_status(result)
                lines.append(f"{status_str} {result.test}")

                if result.failed or result.error:
                    if result.error_message:
                        lines.append(f"  {result.error_message}")
                    if result.test.line:
                        lines.append(f"  File: {result.test.file_path}, Line: {result.test.line}")
                    lines.append("")

        # Summary
        lines.append("")
        lines.append(self._format_summary(results))
        lines.append("=" * 70)
        lines.append("")

        return "\n".join(lines)

    def _format_status(self, result: TestResult) -> str:
        """Format status with optional color"""
        if not self.use_colors:
            return result.status.upper()

        colors = {
            "passed": "\033[92m",  # Green
            "failed": "\033[91m",  # Red
            "error": "\033[91m",   # Red
            "skipped": "\033[93m"  # Yellow
        }
        reset = "\033[0m"

        color = colors.get(result.status, "")
        return f"{color}{result.status.upper()}{reset}"

    def _format_summary(self, results: TestResults) -> str:
        """Format summary line"""
        parts = []

        if results.passed > 0:
            if self.use_colors:
                parts.append(f"\033[92m{results.passed} passed\033[0m")
            else:
                parts.append(f"{results.passed} passed")

        if results.failed > 0:
            if self.use_colors:
                parts.append(f"\033[91m{results.failed} failed\033[0m")
            else:
                parts.append(f"{results.failed} failed")

        if results.errors > 0:
            if self.use_colors:
                parts.append(f"\033[91m{results.errors} errors\033[0m")
            else:
                parts.append(f"{results.errors} errors")

        if results.skipped > 0:
            parts.append(f"{results.skipped} skipped")

        summary = ", ".join(parts)
        summary += f" in {results.total_duration:.2f}s"

        return summary


class JSONReporter(TestReporter):
    """JSON output reporter for CI/CD integration"""

    def report(self, results: TestResults) -> str:
        """Generate JSON report"""
        data: Dict[str, Any] = {
            "total": results.total,
            "passed": results.passed,
            "failed": results.failed,
            "errors": results.errors,
            "skipped": results.skipped,
            "success_rate": round(results.success_rate, 2),
            "duration": round(results.total_duration, 3),
            "tests": []
        }

        for result in results.results:
            test_data = {
                "name": result.test.name,
                "file": result.test.file_path,
                "line": result.test.line,
                "status": result.status,
                "duration": round(result.duration, 3)
            }

            if result.error_message:
                test_data["error"] = result.error_message

            if result.traceback:
                test_data["traceback"] = result.traceback

            data["tests"].append(test_data)

        return json.dumps(data, indent=2)
