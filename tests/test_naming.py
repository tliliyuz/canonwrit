"""命名迁移：CLI 只暴露 canonwrit 主命令，旧别名已退役（ADR-0026 阶段三）。"""

from __future__ import annotations

import tomllib
import unittest
from pathlib import Path


class NamingTest(unittest.TestCase):
    def test_cli_exposes_only_canonwrit_entry_point(self) -> None:
        root = Path(__file__).resolve().parents[1]
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = data["project"]["scripts"]
        self.assertEqual(scripts.get("canonwrit"), "governance_lib.cli:main")
        self.assertNotIn("governance", scripts)


if __name__ == "__main__":
    unittest.main()
