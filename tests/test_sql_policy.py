"""SQLite文へ実行時の値を直接補間しない規約を検証する"""

from __future__ import annotations

import ast
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).parents[1]
SQL_METHODS = {"execute", "executemany", "executescript"}


def _imports_sqlite3(tree: ast.AST) -> bool:
    """標準SQLite driverを直接利用するmoduleだけを検査対象にする"""

    for node in ast.walk(tree):
        if isinstance(node, ast.Import) and any(alias.name == "sqlite3" for alias in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
            return True
    return False


class SqlPolicyTest(TestCase):
    """Application所有のPython sourceにSQL文字列構築の境界を適用する"""

    def test_sql_statements_are_not_built_from_runtime_values(self) -> None:
        """SQL構造へ未検証の実行時値を混ぜる文字列構築を拒否する"""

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
