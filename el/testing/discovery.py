from __future__ import annotations
"""
Test discovery for EL testing framework
"""

import os
from pathlib import Path
from typing import List
from .models import TestFile, TestFunction
from el.lexer import Lexer
from el.parser import Parser
from el.ast_nodes import FuncDef, Block


class TestDiscoverer:
    """Discovers test files and functions"""

    def __init__(self, pattern: str = "test_*.el"):
        self.pattern = pattern

    def discover(self, path: str) -> List[TestFile]:
        """
        Discover all test files in a directory or a single file.

        Args:
            path: Directory or file path to search

        Returns:
            List of TestFile objects
        """
        path_obj = Path(path)

        if path_obj.is_file():
            # Single file
            if self._is_test_file(path_obj):
                test_file = self._collect_tests_from_file(str(path_obj))
                return [test_file] if test_file else []
            return []

        elif path_obj.is_dir():
            # Directory - find all matching files
            test_files = []
            for el_file in path_obj.rglob("*.el"):
                if self._is_test_file(el_file):
                    test_file = self._collect_tests_from_file(str(el_file))
                    if test_file and test_file.tests:
                        test_files.append(test_file)
            return sorted(test_files, key=lambda f: f.path)

        return []

    def _is_test_file(self, path: Path) -> bool:
        """Check if a file matches the test pattern"""
        name = path.name
        # Match test_*.el or *_test.el
        return (name.startswith("test_") and name.endswith(".el")) or name.endswith("_test.el")

    def _collect_tests_from_file(self, file_path: str) -> TestFile | None:
        """
        Parse an EL file and extract test functions.

        Args:
            file_path: Path to the EL file

        Returns:
            TestFile object with collected tests
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                code = f.read()

            # Parse the file
            lexer = Lexer(code)
            tokens = lexer.lex()
            parser = Parser(tokens)
            ast = parser.parse()

            # Extract test functions
            tests = self._extract_test_functions(ast, file_path)

            return TestFile(path=file_path, tests=tests)

        except Exception as e:
            # If we can't parse the file, skip it
            return None

    def _extract_test_functions(self, block: Block, file_path: str) -> List[TestFunction]:
        """
        Extract all test functions from AST.

        A test function is any function whose name starts with 'test_'.
        """
        tests = []

        for stmt in block.statements:
            if isinstance(stmt, FuncDef):
                if stmt.name.startswith("test_"):
                    test = TestFunction(
                        name=stmt.name,
                        file_path=file_path,
                        line=stmt.line if hasattr(stmt, 'line') else 0
                    )
                    tests.append(test)

        return tests
