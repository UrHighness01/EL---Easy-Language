"""
Data models for the EL testing framework
"""

from dataclasses import dataclass, field
from typing import Optional, List
from pathlib import Path


@dataclass
class TestFunction:
    """Represents a single test function"""
    name: str
    file_path: str
    line: int = 0

    def __str__(self) -> str:
        return f"{Path(self.file_path).name}::{self.name}"


@dataclass
class TestFile:
    """Represents a test file containing multiple tests"""
    path: str
    tests: List[TestFunction] = field(default_factory=list)

    def __str__(self) -> str:
        return f"{Path(self.path).name} ({len(self.tests)} tests)"


@dataclass
class TestResult:
    """Result of running a single test"""
    test: TestFunction
    status: str  # "passed", "failed", "error", "skipped"
    duration: float = 0.0
    error_message: Optional[str] = None
    traceback: Optional[str] = None

    @property
    def passed(self) -> bool:
        return self.status == "passed"

    @property
    def failed(self) -> bool:
        return self.status == "failed"

    @property
    def error(self) -> bool:
        return self.status == "error"

    @property
    def skipped(self) -> bool:
        return self.status == "skipped"

    def __str__(self) -> str:
        status_symbol = {
            "passed": "✓",
            "failed": "✗",
            "error": "E",
            "skipped": "S"
        }.get(self.status, "?")
        return f"{status_symbol} {self.test}"


@dataclass
class TestResults:
    """Collection of all test results"""
    results: List[TestResult] = field(default_factory=list)
    total_duration: float = 0.0

    def add(self, result: TestResult):
        """Add a test result"""
        self.results.append(result)
        self.total_duration += result.duration

    @property
    def total(self) -> int:
        return len(self.results)

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if r.failed)

    @property
    def errors(self) -> int:
        return sum(1 for r in self.results if r.error)

    @property
    def skipped(self) -> int:
        return sum(1 for r in self.results if r.skipped)

    @property
    def failed_tests(self) -> List[TestResult]:
        return [r for r in self.results if r.failed or r.error]

    @property
    def success_rate(self) -> float:
        if self.total == 0:
            return 0.0
        return (self.passed / self.total) * 100.0
