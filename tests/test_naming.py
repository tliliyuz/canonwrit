"""命名迁移：CLI 同时暴露旧命令与 canonwrit 别名。"""

from __future__ import annotations

import tomllib
import unittest
from pathlib import Path


class NamingTest(unittest.TestCase):
    def test_cli_exposes_brand_and_legacy_entry_points(self) -> None:
        root = Path(__file__).resolve().parents[1]
        data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        scripts = data["project"]["scripts"]
        self.assertEqual(scripts.get("governance"), "governance_lib.cli:main")
        self.assertEqual(scripts.get("canonwrit"), "governance_lib.cli:main")


if __name__ == "__main__":
    unittest.main()