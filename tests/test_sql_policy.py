"""Check that SQLite statements exclude directly interpolated runtime values."""

from __future__ import annotations

import ast
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).parents[1]
SQL_METHODS = {"execute", "executemany", "executescript"}


def _imports_sqlite3(tree: ast.AST) -> bool:
    """Inspect only modules using the standard SQLite driver directly."""

    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(alias.name == "sqlite3" for alias in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
            return True
    return False


class SqlPolicyTest(TestCase):
    """Enforce SQL construction rules in application-owned Python files."""

    def test_sql_statements_are_not_built_from_runtime_values(self) -> None:
        """Reject queries that embed unchecked runtime input in SQL structure."""

        problems: list[str] = []
        for path in sorted((*ROOT.joinpath("backend").rglob("*.py"), *ROOT.joinpath("services").rglob("*.py"))):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            if not _imports_sqlite3(tree):
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                    continue
                if node.func.attr not in SQL_METHODS or not node.args:
                    continue
                statement = node.args[0]
                if isinstance(statement, (ast.JoinedStr, ast.BinOp, ast.Call)):
                    problems.append(f"{path}:{node.lineno}: SQLを動的に文字列構築している")
                if (
                    isinstance(statement, ast.Constant)
                    and isinstance(statement.value, str)
                    and "?" in statement.value
                    and len(node.args) < 2
                ):
                    problems.append(f"{path}:{node.lineno}: placeholderのparameterがない")
        self.assertFalse(problems, "\n".join(problems))
